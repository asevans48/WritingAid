"""LLM Client for AI integration with Claude, ChatGPT, Gemini, and Hugging Face models."""

import gc
import weakref
from typing import Optional, Dict, List, TYPE_CHECKING
from enum import Enum
from src.ai import offline_load
from src.ai.device_utils import detect_device, can_use_quantization
from src.ai.mlx_utils import register_model_release_hook as _register_model_release_hook


# Sentence-final punctuation set used by the truncation heuristic.
# Includes English + smart-quote forms + a couple of CJK marks so the
# heuristic doesn't false-positive on non-English assistant replies.
_SENTENCE_END_CHARS = '.!?"\'"”’)。！？'


def _looks_truncated(text: str) -> bool:
    """Heuristic: does this assistant reply look cut off mid-thought?

    True when the response is non-trivial (>=1 character of content)
    AND its last non-whitespace character isn't sentence-final
    punctuation. The writing-tool chat caller passes
    ``continue_if_truncated=True`` so a "Yeah, the trick to a strong
    opening is" reply triggers an automatic follow-up rather than
    leaving the user stranded.
    """
    if not text:
        return False
    stripped = text.rstrip()
    if not stripped:
        return False
    return stripped[-1] not in _SENTENCE_END_CHARS

if TYPE_CHECKING:
    from src.ai.conversation_store import ConversationStore


# Registry of *local* LLMClient instances currently holding model weights
# in RAM. Stored as weak refs so a client can still be garbage collected
# normally — the registry finds live instances when RAM must be freed
# (``unload_all_local_clients``). Cloud clients (Claude/ChatGPT/etc.)
# never register here; their "weight" is a network connection.
_LIVE_LOCAL_CLIENTS: "weakref.WeakSet[LLMClient]" = weakref.WeakSet()


# One loaded Hugging Face pipeline shared across LLMClient instances.
_HF_SHARED: dict = {}


def _hf_cache_key(cfg) -> tuple:
    return (cfg.model_id, cfg.quantization, cfg.device, bool(cfg.trust_remote_code))


def release_shared_hf_models() -> None:
    """Drop the shared Hugging Face pipeline and free its memory."""
    if not _HF_SHARED:
        return
    _HF_SHARED.clear()
    import gc
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        elif hasattr(torch, "mps") and torch.backends.mps.is_available():
            torch.mps.empty_cache()
    except Exception:
        pass


def _release_clients_holding(model_ids) -> None:
    """Drop models another load needs room for; these clients reload on use."""
    for client in list(_LIVE_LOCAL_CLIENTS):
        if client._mlx_model is not None and id(client._mlx_model) in model_ids:
            client.unload()
            client._mlx_released_for_room = True


_register_model_release_hook(_release_clients_holding)


def unload_all_local_clients(clear_cuda: bool = True,
                             clear_mlx: bool = True) -> int:
    """Drop every loaded local model from RAM. Returns count unloaded.

    Used by the Training Studio before kicking off a fine-tune so the
    base model + dataset have room to load. Safe to call when no local
    clients are loaded — it's a no-op then.

    The clients themselves stay alive (so per-task LLM caches don't
    need to be invalidated), but their weights are gone. The next call
    to ``generate_text`` would need to be on a fresh client; callers
    that still hold a reference should drop it after this call.
    """
    n = 0
    for client in list(_LIVE_LOCAL_CLIENTS):
        if client.has_loaded_local_model():
            try:
                client.unload()
                n += 1
            except Exception as e:
                print(f"[llm_client] unload failed: {e}")
    release_shared_hf_models()
    if clear_mlx:
        # The shared slot also holds a reference; without this the
        # weights never actually left memory.
        try:
            from src.ai.mlx_utils import get_mlx_cache
            get_mlx_cache().unload()
        except Exception:
            pass

    # Aggressive cache clears so the freed weights actually return
    # memory to the OS (otherwise PyTorch / MLX may keep large arenas
    # cached for the next allocation).
    if clear_cuda:
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                torch.cuda.synchronize()
        except Exception:
            pass
    if clear_mlx:
        try:
            import mlx.core as mx
            # Newer MLX exposes mx.clear_cache directly; older versions
            # only had mx.metal.clear_cache. Try the new path first.
            if hasattr(mx, "clear_cache"):
                mx.clear_cache()
            elif hasattr(mx, "metal") and hasattr(mx.metal, "clear_cache"):
                mx.metal.clear_cache()
        except Exception:
            pass
    gc.collect()
    return n


class LLMProvider(Enum):
    """Supported LLM providers."""
    CLAUDE = "claude"
    CHATGPT = "chatgpt"
    GEMINI = "gemini"
    HUGGINGFACE = "huggingface"
    HUGGINGFACE_LOCAL = "huggingface_local"  # Local model via transformers
    MLX_LOCAL = "mlx_local"  # Local model via MLX (Apple Silicon)
    SERVER = "server"  # Your own OpenAI-compatible model server (see model_server.py)


class HuggingFaceConfig:
    """Configuration for Hugging Face models."""

    def __init__(
        self,
        model_id: str,
        use_local: bool = False,
        device: str = "auto",
        quantization: Optional[str] = None,  # "4bit", "8bit", or None
        max_memory: Optional[Dict[str, str]] = None,
        trust_remote_code: bool = False
    ):
        self.model_id = model_id
        self.use_local = use_local
        self.device = device
        self.quantization = quantization
        self.max_memory = max_memory
        self.trust_remote_code = trust_remote_code


class LLMClient:
    """Unified client for multiple LLM providers."""

    def __init__(
        self,
        provider: LLMProvider,
        api_key: str = "",
        model: Optional[str] = None,
        hf_config: Optional[HuggingFaceConfig] = None,
        conversation_store: Optional['ConversationStore'] = None,
        enable_conversation_logging: bool = False,
        server_url: Optional[str] = None,
    ):
        """Initialize LLM client with specified provider.

        Args:
            provider: The LLM provider to use
            api_key: API key for cloud providers
            model: Model name/ID to use
            hf_config: Configuration for Hugging Face models
            conversation_store: Store for saving rated conversations
            enable_conversation_logging: Whether to log conversations for rating
            server_url: For ``SERVER``, a task's own server (V.6): its address
                is used instead of the app-wide one, and only ``api_key`` is
                sent to it (the app-wide server's key never is).
        """
        self.provider = provider
        self.api_key = api_key
        self.hf_config = hf_config
        self.conversation_store = conversation_store
        self.enable_conversation_logging = enable_conversation_logging

        # Conversation history for current session
        self._current_messages: List[Dict[str, str]] = []

        # The model's name: the one asked for; for a local model, the one
        # its config loads (never the provider's default, which named a
        # different model in results and logs); else the provider's default.
        local_id = (getattr(hf_config, "model_id", "") or "") if provider in (
            LLMProvider.HUGGINGFACE_LOCAL, LLMProvider.MLX_LOCAL) else ""
        self.model = model or local_id or self._get_default_model()

        # Initialize provider-specific client
        self.client = None
        self._hf_pipeline = None
        self._hf_tokenizer = None
        self._mlx_model = None
        self._mlx_tokenizer = None
        self._mlx_released_for_room = False

        if provider == LLMProvider.CLAUDE:
            import anthropic  # SDKs load on use: only the chosen provider's
            self.client = anthropic.Anthropic(api_key=api_key)
        elif provider == LLMProvider.CHATGPT:
            import openai
            openai.api_key = api_key
            self.client = openai
        elif provider == LLMProvider.GEMINI:
            from google import genai
            self.client = genai.Client(api_key=api_key)
        elif provider == LLMProvider.SERVER:
            from src.ai import model_server
            if server_url is not None:               # a task's own server (V.6)
                self.server_url = model_server.normalize_url(server_url)
                if not self.server_url:
                    raise ValueError("The task's server has no address.")
                self.api_key = api_key or model_server.NO_KEY
            else:
                conf = model_server.settings()
                self.server_url = model_server.normalize_url(conf["url"])
                if not self.server_url:
                    raise ValueError("No model server address is set (Settings › Model "
                                     "Configuration › Model server).")
                if not api_key or api_key == model_server.NO_KEY:
                    self.api_key = conf["api_key"] or model_server.NO_KEY
        elif provider == LLMProvider.HUGGINGFACE:
            self._init_huggingface_api()
        elif provider == LLMProvider.HUGGINGFACE_LOCAL:
            self._init_huggingface_local()
            _LIVE_LOCAL_CLIENTS.add(self)
        elif provider == LLMProvider.MLX_LOCAL:
            self._init_mlx_local()
            _LIVE_LOCAL_CLIENTS.add(self)

    # ── RAM management for local providers ──

    def has_loaded_local_model(self) -> bool:
        """True if this client currently holds model weights in RAM.

        Cloud clients always return False. After ``unload()`` this also
        returns False until something reloads the weights.
        """
        if self.provider == LLMProvider.HUGGINGFACE_LOCAL:
            return self._hf_pipeline is not None
        if self.provider == LLMProvider.MLX_LOCAL:
            return self._mlx_model is not None
        return False

    def loaded_model_label(self) -> str:
        """Human-readable label for memory-usage dialogs."""
        if self.has_loaded_local_model():
            backend = ("MLX" if self.provider == LLMProvider.MLX_LOCAL
                       else "HuggingFace")
            return f"{self.model} ({backend})"
        return ""

    def unload(self) -> None:
        """Drop this client's model weights from RAM.

        Idempotent — calling on a client that hasn't loaded anything is
        a no-op. Safe to call from any thread *as long as* nothing else
        is currently calling ``generate_text`` on the same client. The
        Training Studio gates this behind a user-facing alert before
        kicking off a fine-tune.

        After unload, the client object remains valid but
        ``has_loaded_local_model()`` returns False. Callers that want
        to use it again should typically construct a fresh client.
        """
        if self.provider not in (LLMProvider.HUGGINGFACE_LOCAL,
                                 LLMProvider.MLX_LOCAL):
            return
        # Drop pipeline / tokenizer / model references. The Python GC
        # then reclaims the underlying tensors when no one else holds
        # them; the cache-clear in ``unload_all_local_clients`` returns
        # the freed buffers to the OS.
        self._hf_pipeline = None
        self._hf_tokenizer = None
        self._mlx_model = None
        self._mlx_tokenizer = None

    def _init_huggingface_api(self) -> None:
        """Initialize Hugging Face Inference API client."""
        try:
            from huggingface_hub import InferenceClient
            self.client = InferenceClient(token=self.api_key)
        except ImportError:
            raise ImportError(
                "huggingface_hub is required for Hugging Face API. "
                "Install with: pip install huggingface_hub"
            )

    def _init_huggingface_local(self) -> None:
        """Initialize local Hugging Face model with cross-platform support."""
        if not self.hf_config:
            raise ValueError("HuggingFaceConfig is required for local models")

        # The chat builds a fresh client per turn; don't reload weights.
        key = _hf_cache_key(self.hf_config)
        cached = _HF_SHARED.get(key)
        if cached is not None:
            print(f"Using cached local model: {self.hf_config.model_id}")
            self._hf_pipeline, self._hf_tokenizer = cached
            return
        # Only one shared model at a time, released before the next loads.
        if _HF_SHARED:
            release_shared_hf_models()

        try:
            import sys
            from src.utils.heavy_imports import load_quietly
            load_quietly("torch")
            import torch
            from src.ai.mlx_utils import ensure_torchvision_usable
            ensure_torchvision_usable()
            load_quietly("transformers:AutoTokenizer")
            from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline

            # Increase recursion limit to prevent stack overflow
            old_recursion_limit = sys.getrecursionlimit()
            sys.setrecursionlimit(5000)

            try:
                model_kwargs = {
                    "low_cpu_mem_usage": True,
                    "attn_implementation": "eager",  # Avoid flash attention stack overflow
                }

                # Use shared device detection utility
                device_name, dtype, use_device_map = detect_device()

                # Handle user-specified device override
                if self.hf_config.device != "auto":
                    if self.hf_config.device == "cpu":
                        device_name = "cpu"
                        dtype = torch.float32
                        use_device_map = False
                    elif self.hf_config.device == "cuda" and torch.cuda.is_available():
                        device_name = "cuda"
                        dtype = torch.float16
                        use_device_map = True
                    elif self.hf_config.device == "mps" and hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
                        device_name = "mps"
                        dtype = torch.bfloat16
                        use_device_map = False

                print(f"Device configuration - device: {device_name}, dtype: {dtype}, device_map: {use_device_map}")

                # Handle quantization (only works with CUDA)
                quantization_enabled = False
                if self.hf_config.quantization in ["4bit", "8bit"]:
                    if can_use_quantization(device_name):
                        # Check if GPU architecture supports bitsandbytes.
                        # Blackwell (sm_120 / CC 12.0+) is not yet supported
                        # by bnb's CUDA kernels — skip quantization and load
                        # in bfloat16 instead. A 7B model in bf16 fits 16 GB.
                        _cc = torch.cuda.get_device_capability(0)
                        if _cc[0] >= 12:
                            print(
                                f"Note: Skipping {self.hf_config.quantization} "
                                f"quantization — bitsandbytes does not yet "
                                f"support compute capability {_cc[0]}.{_cc[1]} "
                                f"(Blackwell). Loading in bfloat16 instead."
                            )
                            dtype = torch.bfloat16
                        else:
                            from transformers import BitsAndBytesConfig
                            if self.hf_config.quantization == "4bit":
                                model_kwargs["quantization_config"] = BitsAndBytesConfig(
                                    load_in_4bit=True,
                                    bnb_4bit_compute_dtype=torch.bfloat16
                                )
                            else:  # 8bit
                                model_kwargs["quantization_config"] = BitsAndBytesConfig(
                                    load_in_8bit=True
                                )
                            model_kwargs["device_map"] = "auto"
                            quantization_enabled = True
                            print(f"Using {self.hf_config.quantization} quantization on CUDA")
                    else:
                        print(f"Warning: {self.hf_config.quantization} quantization only works with CUDA. Using standard precision on {device_name}.")

                # Set device_map for CUDA (if not already set by quantization)
                if use_device_map and device_name == "cuda" and not quantization_enabled:
                    model_kwargs["device_map"] = "auto"

                # Memory limits (primarily for CUDA)
                if self.hf_config.max_memory and device_name == "cuda":
                    model_kwargs["max_memory"] = self.hf_config.max_memory

                # Trust remote code (for some models like Phi, Qwen)
                if self.hf_config.trust_remote_code:
                    model_kwargs["trust_remote_code"] = True

                # Load tokenizer
                self._hf_tokenizer = offline_load.pretrained(
                    AutoTokenizer, self.hf_config.model_id,
                    trust_remote_code=self.hf_config.trust_remote_code
                )

                print(f"Loading model on {device_name} with dtype {dtype}")

                # Load model
                model = offline_load.pretrained(
                    AutoModelForCausalLM, self.hf_config.model_id,
                    torch_dtype=dtype,
                    **model_kwargs
                )

                # Move to target device if not using device_map
                if "device_map" not in model_kwargs:
                    model = model.to(device_name)
                    print(f"Model moved to {device_name}")

                # Create pipeline with correct device parameter
                # For CUDA with device_map, use device=-1 to let device_map handle it
                # For MPS/CPU, use device name string
                if "device_map" in model_kwargs:
                    pipeline_device = -1  # Let device_map handle it
                elif device_name == "cuda":
                    pipeline_device = 0  # First CUDA device
                else:
                    pipeline_device = device_name  # "mps" or "cpu"

                self._hf_pipeline = pipeline(
                    "text-generation",
                    model=model,
                    tokenizer=self._hf_tokenizer,
                    device=pipeline_device
                )

                _HF_SHARED[key] = (self._hf_pipeline, self._hf_tokenizer)
                print(f"Model initialized successfully on {device_name}")

            finally:
                # Always restore original recursion limit
                sys.setrecursionlimit(old_recursion_limit)

        except ImportError as e:
            raise ImportError(
                f"transformers and torch are required for local models. "
                f"Install with: pip install transformers torch. Error: {e}"
            )

    def _init_mlx_local(self) -> None:
        """Initialize local MLX model for Apple Silicon.

        Uses the global MLXModelCache to share a single loaded model across
        all LLMClient instances and the RephrasingAgent, avoiding duplicate
        loads that waste memory and time.
        """
        if not self.hf_config:
            raise ValueError("HuggingFaceConfig is required for MLX models")

        try:
            model_id = self.hf_config.model_id
            quantization = self.hf_config.quantization

            # Shared with RephrasingAgent and the model cache: one load,
            # one copy in memory, previous model released first.
            from src.ai.mlx_utils import get_mlx_cache, load_mlx_model
            cache = get_mlx_cache()
            if cache.is_loaded(model_id):
                print(f"Using cached MLX model: {model_id}")
            else:
                print(f"Loading MLX model: {model_id}")
            self._mlx_model, self._mlx_tokenizer = load_mlx_model(model_id)

            # Apply on-the-fly quantization if requested and model isn't already quantized.
            already_quantized = "4bit" in model_id or "8bit" in model_id
            if quantization and not already_quantized:
                try:
                    import mlx.nn as nn
                    import mlx.core as mx

                    bits = 4 if quantization == "4bit" else 8
                    group_size = 64

                    print(f"Applying MLX {bits}-bit quantization (group_size={group_size})...")
                    nn.quantize(self._mlx_model, group_size=group_size, bits=bits)
                    mx.eval(self._mlx_model.parameters())
                    print(f"MLX {bits}-bit quantization applied successfully.")

                except Exception as q_err:
                    print(f"Warning: MLX quantization failed ({q_err}). Running in full precision.")

            print(f"MLX model initialized successfully: {model_id}")

        except ImportError as e:
            raise ImportError(
                f"mlx-lm is required for MLX models on Apple Silicon. "
                f"Install with: pip install mlx mlx-lm. Error: {e}"
            )

    def _get_default_model(self) -> str:
        """Get default model for provider."""
        defaults = {
            LLMProvider.CLAUDE: "claude-3-5-sonnet-20241022",
            LLMProvider.CHATGPT: "gpt-4-turbo-preview",
            LLMProvider.GEMINI: "gemini-2.0-flash-exp",
            LLMProvider.HUGGINGFACE: "mistralai/Mistral-7B-Instruct-v0.2",
            LLMProvider.HUGGINGFACE_LOCAL: "microsoft/phi-2",
            LLMProvider.MLX_LOCAL: "mlx-community/Llama-3.2-3B-Instruct-4bit"
        }
        return defaults.get(self.provider, "")

    def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        task_type: str = "general",
        conversation_history: Optional[List[Dict[str, str]]] = None,
        continue_if_truncated: bool = False,
        max_continuations: int = 2,
    ) -> str:
        """Generate text using the configured LLM provider.

        Args:
            prompt: The user prompt
            system_prompt: Optional system instructions
            max_tokens: Maximum tokens in response
            temperature: Creativity/randomness (0-1)
            task_type: Type of task for conversation logging
            conversation_history: Prior turns as [{"role": "user"|"assistant", "content": str}, ...]
            continue_if_truncated: when True, after the initial pass
                we run a "looks truncated" heuristic on the response;
                if it cut off mid-thought (no sentence-final punct +
                ran near max_tokens) we feed the partial back as
                assistant context and ask the model to continue, up
                to ``max_continuations`` extra rounds. Used by the
                writing tool's chat path so users don't see partial
                replies on small local models.
            max_continuations: hard cap on extra "continue" rounds
                when ``continue_if_truncated`` is True. Each extra
                round costs ``max_tokens`` more output budget.

        Returns:
            Generated text response
        """
        # L.6: an online model never gets a project kept on the writer's own
        # machines; the model at home answers, or nothing is sent.
        from src.ai import own_machines
        home = own_machines.before_sending(self)
        if home is not None:
            if isinstance(home, str):
                return home
            return home.generate_text(prompt, system_prompt, max_tokens=max_tokens,
                                      temperature=temperature, task_type=task_type,
                                      conversation_history=conversation_history,
                                      continue_if_truncated=continue_if_truncated,
                                      max_continuations=max_continuations)

        from src.ai.sampling import capture as _capture; _capture.new_call()   # T.1: a recorded reply is the last call's passes (nothing while not recording)

        # Track messages for conversation logging
        if self.enable_conversation_logging:
            if system_prompt and not self._current_messages:
                self._current_messages.append({"role": "system", "content": system_prompt})
            self._current_messages.append({"role": "user", "content": prompt})

        # L.7: the last guard. A request too long for the model's known
        # context is shortened (its earlier turns, then the reply) or not
        # sent; one that fits goes exactly as before.
        from src.ai import context_budget
        fitted = context_budget.guard(self, prompt, system_prompt, conversation_history,
                                      max_tokens)
        if fitted.refused:
            return f"Error generating text: {fitted.refused}"
        if fitted.changed:
            conversation_history, max_tokens = fitted.history, fitted.max_tokens

        history = list(conversation_history or [])

        def _one_pass(p, hist):
            if self.provider == LLMProvider.CLAUDE:
                return self._generate_claude(p, system_prompt, max_tokens, temperature, hist)
            elif self.provider == LLMProvider.CHATGPT:
                return self._generate_chatgpt(p, system_prompt, max_tokens, temperature, hist)
            elif self.provider == LLMProvider.GEMINI:
                return self._generate_gemini(p, system_prompt, max_tokens, temperature, hist)
            elif self.provider == LLMProvider.HUGGINGFACE:
                return self._generate_huggingface_api(p, system_prompt, max_tokens, temperature, hist)
            elif self.provider == LLMProvider.HUGGINGFACE_LOCAL:
                return self._generate_huggingface_local(p, system_prompt, max_tokens, temperature, hist)
            elif self.provider == LLMProvider.MLX_LOCAL:
                return self._generate_mlx_local(p, system_prompt, max_tokens, temperature, hist)
            elif self.provider == LLMProvider.SERVER:
                return self._generate_server(p, system_prompt, max_tokens, temperature, hist)
            return f"Error: Unknown provider {self.provider}"

        try:
            response = _one_pass(prompt, history)

            # Auto-continuation. Cloud LLMs almost never truncate at
            # 4k tokens; this is targeted at local models that hit
            # their max_new_tokens budget mid-sentence. We keep the
            # heuristic conservative: only continue when the response
            # is non-empty AND lacks sentence-final punctuation. The
            # follow-up round uses the partial as the assistant's
            # most-recent turn so the model literally finishes the
            # thought rather than restarting.
            if continue_if_truncated:
                rounds = 0
                while (rounds < max_continuations
                        and _looks_truncated(response)):
                    rounds += 1
                    follow_history = history + [
                        {"role": "user", "content": prompt},
                        {"role": "assistant", "content": response},
                    ]
                    next_chunk = _one_pass(
                        "Continue exactly from where you left off — "
                        "do not repeat any text you already produced.",
                        follow_history)
                    if not next_chunk or not next_chunk.strip():
                        break
                    # Glue with a single space if the partial didn't
                    # end with whitespace already.
                    glue = "" if response.endswith((" ", "\n")) else " "
                    response = (response + glue + next_chunk).strip()

            from src.ai.output_sanitizer import clean_reply   # A.4: leaked tokens, once, here
            response = clean_reply(response)
            # Log assistant response
            if self.enable_conversation_logging:
                self._current_messages.append({"role": "assistant", "content": response})

            return response
        except Exception as e:
            return f"Error generating text: {str(e)}"

    def _generate_huggingface_api(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
        history: List[Dict[str, str]] = None
    ) -> str:
        """Generate text using Hugging Face Inference API."""
        history_text = ""
        if history:
            parts = []
            for msg in history:
                role_tag = "<|user|>" if msg["role"] == "user" else "<|assistant|>"
                parts.append(f"{role_tag}\n{msg['content']}")
            history_text = "\n".join(parts) + "\n"

        if system_prompt:
            full_prompt = f"<|system|>\n{system_prompt}\n{history_text}<|user|>\n{prompt}\n<|assistant|>\n"
        else:
            full_prompt = f"{history_text}<|user|>\n{prompt}\n<|assistant|>\n"

        response = self.client.text_generation(
            full_prompt,
            model=self.model,
            max_new_tokens=max_tokens,
            temperature=temperature,
            do_sample=True
        )
        return response

    def _generate_huggingface_local(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
        history: List[Dict[str, str]] = None
    ) -> str:
        """Generate text using local Hugging Face model."""
        if not self._hf_pipeline:
            raise RuntimeError("Local model pipeline not initialized")

        # Use the model's own chat template (Gemma, Llama, Mistral, Phi
        # and Qwen all differ; hard-coded ChatML only suits Qwen-style
        # models and badly degrades the rest). apply_chat_template_safe
        # folds the system prompt into the first user turn for families
        # without a system role, such as Gemma.
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.extend(history or [])
        messages.append({"role": "user", "content": prompt})
        try:
            from src.ai.chat_template_fallbacks import apply_chat_template_safe
            full_prompt = apply_chat_template_safe(
                self._hf_tokenizer, messages,
                model_id=self.hf_config.model_id if self.hf_config else "",
                add_generation_prompt=True)
        except Exception:
            parts = []
            for msg in messages:
                parts.append(f"<|im_start|>{msg['role']}\n{msg['content']}<|im_end|>")
            parts.append("<|im_start|>assistant\n")
            full_prompt = "\n".join(parts)
        # The pipeline's tokenizer adds BOS itself; a template-rendered
        # BOS on top of that doubles it, which noticeably hurts Gemma.
        bos = getattr(self._hf_tokenizer, "bos_token", None)
        if bos and full_prompt.startswith(bos):
            full_prompt = full_prompt[len(bos):]

        outputs = self._hf_pipeline(
            full_prompt,
            max_new_tokens=max_tokens,
            temperature=temperature,
            do_sample=True,
            pad_token_id=self._hf_tokenizer.eos_token_id,
            return_full_text=False
        )

        return outputs[0]['generated_text'].strip()

    def _generate_mlx_local(self, *args, **kwargs) -> str:
        from src.ai.mlx_utils import MLX_GENERATE_LOCK, load_mlx_model
        if self._mlx_released_for_room and self._mlx_model is None:
            from src.ai import device_lock
            device_lock.acquire()     # M.1: any wait happens outside the generate lock
        with MLX_GENERATE_LOCK:
            if self._mlx_released_for_room and self._mlx_model is None:
                self._mlx_model, self._mlx_tokenizer = load_mlx_model(self.hf_config.model_id)
                self._mlx_released_for_room = False
            return self._generate_mlx_loaded(*args, **kwargs)

    def _generate_mlx_loaded(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
        history: List[Dict[str, str]] = None
    ) -> str:
        """Generate text using local MLX model on Apple Silicon."""
        if not self._mlx_model or not self._mlx_tokenizer:
            raise RuntimeError("MLX model not initialized")

        # Build prompt via the safe template applier. Handles three
        # cases:
        #   1. Tokenizer has chat_template configured → use it.
        #   2. Tokenizer is missing chat_template (e.g. Cydonia 24B
        #      v3.1 ships without it) → look up a Jinja template
        #      by model-id family (Mistral / Llama / Qwen / Gemma
        #      / Phi) and pass it via the chat_template= kwarg.
        #   3. Family unknown → plain "System: ... User: ...
        #      Assistant:" fallback string.
        # Fixes: "Cannot use chat template functions because
        # tokenizer.chat_template is not set" on Cydonia and any
        # other community fine-tunes that drop the template field.
        from src.ai.chat_template_fallbacks import (
            apply_chat_template_safe,
        )
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": prompt})
        mlx_model_id = (
            self.hf_config.model_id if self.hf_config else "")
        full_prompt = apply_chat_template_safe(
            self._mlx_tokenizer,
            messages,
            model_id=mlx_model_id,
            add_generation_prompt=True)

        # Try mlx_lm.generate first, fall back to mlx_vlm.generate for
        # newer model architectures (gemma4, etc.)
        from src.ai.mlx_utils import MLX_GENERATE_LOCK
        sampling = getattr(self, "sampling", None) or {}   # A.40: only when a way sets it
        from src.ai.sampling import capture as _capture   # T.1
        with MLX_GENERATE_LOCK:
            try:
                from mlx_lm import generate
                from mlx_lm.sample_utils import make_sampler
                sampler = make_sampler(temp=temperature, **{k: v for k, v in sampling.items()
                                                            if k in ("top_p", "min_p", "top_k")})
                _extra = _capture.mlx_kwargs(sampling)   # T.1: repetition_penalty as a logits processor; {} when unset
                from src.ai.sampling import segments as _segments; _plan = _segments.current()   # T.4: None unless a gate entry has "segments" for this model
                if _plan is not None:   # T.4: in segments, the policy between them; the rest at today's settings if it fails part-way
                    response = _segments.run_mlx(_plan, self._mlx_model, self._mlx_tokenizer, full_prompt, max_tokens, model_id=mlx_model_id, fallback=lambda p, n: generate(self._mlx_model, self._mlx_tokenizer, prompt=p, max_tokens=n, sampler=make_sampler(temp=_plan.base_temperature), verbose=False))
                elif _capture.active() is not None:   # T.1: recording: the same text, read token by token
                    response = _capture.mlx_generate(self._mlx_model, self._mlx_tokenizer, full_prompt, max_tokens, sampler, _extra)
                else:
                    response = generate(
                        self._mlx_model,
                        self._mlx_tokenizer,
                        prompt=full_prompt,
                        max_tokens=max_tokens,
                        sampler=sampler,
                        verbose=False,
                        **_extra
                    )
            except Exception:
                # Model was likely loaded via mlx_vlm — use its generate
                from mlx_vlm import generate as vlm_generate
                response = vlm_generate(
                    self._mlx_model,
                    self._mlx_tokenizer,
                    full_prompt,
                    max_tokens=max_tokens,
                    temperature=temperature,   # mlx_vlm reads ``temperature``; ``temp`` was ignored (greedy)
                    **{k: v for k, v in sampling.items() if k in ("top_p", "min_p", "top_k", "repetition_penalty")},   # T.1: and the penalty
                    verbose=False
                )

        # mlx_vlm.generate may return a GenerationResult object, not a string
        if not isinstance(response, str):
            response = getattr(response, 'text', '') or str(response)

        return response.strip()

    def _generate_claude(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
        history: List[Dict[str, str]] = None
    ) -> str:
        """Generate text using Claude."""
        messages = list(history) if history else []
        messages.append({"role": "user", "content": prompt})

        kwargs = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": messages
        }

        if system_prompt:
            kwargs["system"] = system_prompt

        response = self.client.messages.create(**kwargs)
        return response.content[0].text

    def _generate_chatgpt(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
        history: List[Dict[str, str]] = None
    ) -> str:
        """Generate text using ChatGPT."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": prompt})

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature
        )
        return response.choices[0].message.content

    def _generate_server(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
        history: List[Dict[str, str]] = None
    ) -> str:
        """Generate text on the user's own OpenAI-compatible server."""
        from src.ai import model_server
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": prompt})
        sampling = getattr(self, "sampling", None)        # A.40: only when a way sets it
        from src.ai.sampling import capture as _capture; _logp = _capture.request_extra(temperature)   # T.1: logprobs only while recording
        if sampling or _logp:
            try:
                data = model_server.chat_data(self.server_url, self.model, messages,
                                              api_key=self.api_key, max_tokens=max_tokens,
                                              temperature=temperature, extra=dict(sampling or {}, **_logp))
            except model_server.ServerError as e:   # T.1: a server that refuses logprobs is asked as before
                if not _logp or e.kind != "bad":
                    raise
                data = model_server.chat_data(self.server_url, self.model, messages,
                                              api_key=self.api_key, max_tokens=max_tokens,
                                              temperature=temperature, extra=dict(sampling or {}) or None)
            _capture.note_reply(data)
            self.last_finish = model_server.finish_reason(data)
            return model_server.reply_text(data)
        return model_server.chat(self.server_url, self.model, messages,
                                 api_key=self.api_key, max_tokens=max_tokens,
                                 temperature=temperature)

    def _generate_gemini(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
        history: List[Dict[str, str]] = None
    ) -> str:
        """Generate text using Gemini."""
        from google.genai import types

        # Prepend conversation history as formatted text
        history_text = ""
        if history:
            lines = []
            for msg in history:
                role = "User" if msg["role"] == "user" else "Assistant"
                lines.append(f"{role}: {msg['content']}")
            history_text = "\n".join(lines) + "\n\n"

        full_prompt = history_text + prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{full_prompt}"

        config = types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_tokens
        )

        response = self.client.models.generate_content(
            model=self.model,
            contents=full_prompt,
            config=config
        )
        return response.text
