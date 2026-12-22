"""Project model - Root level encapsulating all writer work."""

from typing import Any, List, Dict, Optional, Tuple, Union
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, field_validator, model_validator
from datetime import datetime
from pathlib import Path
import json
import os
import re

from src.data import safe_store

# Folder (relative to the project dir) holding the main manuscript's
# chapter folders. Subprojects get their own root under SUBPROJECTS_DIR
# so their chapter_NNN folders can never collide with the main ones.
MAIN_CHAPTERS_ROOT = "chapters"
SUBPROJECTS_DIR = "subprojects"
# Subproject ids become folder names — keep them path-safe.
_SAFE_SUBPROJECT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
# Per-subproject sidecar (subprojects/<id>/subproject.json). Lets a
# subproject be recovered if the project file loses it — e.g. after an
# older app version, which doesn't know about subprojects, re-saves.
SUBPROJECT_SIDECAR = "subproject.json"

# Finder / AppleDouble metadata. On exFAT, FAT and network drives macOS
# stores each file's extended attributes in a visible "._<name>" file that
# it creates and deletes along with the file. Copies skip these (macOS
# regenerates them) and verification ignores them.
_METADATA_PATTERNS = ("._*", ".DS_Store")


def _is_metadata_file(path: Path) -> bool:
    return path.name.startswith("._") or path.name == ".DS_Store"


def _remove_tree(path: Path) -> bool:
    """Delete a folder tree; True if it's gone afterwards.

    Tolerates files vanishing mid-delete — on exFAT macOS removes a
    file's "._" companion automatically, and a plain rmtree then fails
    with "No such file or directory" half-way through the folder.
    """
    import shutil

    def _ignore_missing(func, p, exc):
        if isinstance(exc, FileNotFoundError):
            return
        raise exc
    for _attempt in range(2):
        if not path.exists():
            break
        try:
            shutil.rmtree(path, onexc=_ignore_missing)
        except OSError as e:
            print(f"  Warning: could not fully remove {path}: {e}")
    sidecar = path.with_name(f"._{path.name}")
    if sidecar.is_file():
        try:
            sidecar.unlink()
        except OSError:
            pass
    return not path.exists()


# Project file format version.
#   1 — everything before subprojects (files have no schema_version)
#   2 — subprojects, per-chapter folder roots, draft scoping
# Files older than CURRENT are backed up once before the first save
# rewrites them (see WriterProject._backup_before_upgrade).
CURRENT_SCHEMA_VERSION = 2

from src.models.worldbuilding_objects import Faction, Myth, ClimatePreset, Flora, Fauna, Technology, Star, StarSystem, Place, Culture, Army, Economy, HistoricalEvent, PowerHierarchy, PoliticalSystem, WorldMap, MagicSystem, GovernmentSystem, JusticeSystem, ServiceSystem
# VideoStudio is optional on the project — imported here for the
# forward-ref string in WriterProject. Importing at module top is
# safe: video_studio/models.py has no cycle with project.py.
from src.video_studio.models import VideoStudio


class WorldBuilding(BaseModel):
    """Worldbuilding section with subsections and individual elements."""
    # Legacy single-text fields (for backwards compatibility)
    mythology: str = ""
    planets: str = ""
    climate: str = ""
    history: str = ""
    politics: str = ""
    military: str = ""
    economy: str = ""
    power_hierarchy: str = ""
    custom_sections: Dict[str, str] = Field(default_factory=dict)

    # Individual elements per category (legacy format for backwards compatibility)
    # Format: {category: {element_name: element_description}}
    mythology_elements: Dict[str, str] = Field(default_factory=dict)
    planets_elements: Dict[str, str] = Field(default_factory=dict)
    climate_elements: Dict[str, str] = Field(default_factory=dict)
    history_elements: Dict[str, str] = Field(default_factory=dict)
    politics_elements: Dict[str, str] = Field(default_factory=dict)
    military_elements: Dict[str, str] = Field(default_factory=dict)
    economy_elements: Dict[str, str] = Field(default_factory=dict)
    power_hierarchy_elements: Dict[str, str] = Field(default_factory=dict)

    # New: Structured worldbuilding objects
    factions: List[Faction] = Field(default_factory=list)
    myths: List[Myth] = Field(default_factory=list)
    places: List[Place] = Field(default_factory=list)  # Places and landmarks
    climate_presets: List[ClimatePreset] = Field(default_factory=list)
    technologies: List[Technology] = Field(default_factory=list)
    flora: List[Flora] = Field(default_factory=list)
    fauna: List[Fauna] = Field(default_factory=list)
    stars: List[Star] = Field(default_factory=list)
    star_systems: List[StarSystem] = Field(default_factory=list)
    cultures: List[Culture] = Field(default_factory=list)  # Cultural systems
    armies: List['Army'] = Field(default_factory=list)  # Military forces linked to factions
    economies: List[Economy] = Field(default_factory=list)  # Economic systems for factions
    maps: List['WorldMap'] = Field(default_factory=list)  # Interactive maps
    historical_events: List[HistoricalEvent] = Field(default_factory=list)  # Timeline events
    hierarchies: List[PowerHierarchy] = Field(default_factory=list)  # Power hierarchies
    political_systems: List[PoliticalSystem] = Field(default_factory=list)  # Political systems
    government_systems: List[GovernmentSystem] = Field(default_factory=list)  # Systems of government
    justice_systems: List[JusticeSystem] = Field(default_factory=list)  # Systems of justice / law
    service_systems: List[ServiceSystem] = Field(default_factory=list)  # Public / civic services
    magic_systems: List['MagicSystem'] = Field(default_factory=list)  # Magic systems

    # User-created encyclopedia entries (project-specific additions to the base knowledge)
    custom_encyclopedia: List[Dict[str, str]] = Field(default_factory=list)

    @field_validator('maps', mode='before')
    @classmethod
    def convert_none_to_empty_list(cls, v):
        """Convert None to empty list for backward compatibility."""
        return v if v is not None else []


class PersonalitySnapshot(BaseModel):
    """A snapshot of a character's personality state at a point in the story."""
    chapter_id: str = ""
    chapter_number: int = 0
    chapter_title: str = ""
    traits_active: List[str] = Field(default_factory=list)
    emotional_state: str = ""
    behavior_examples: str = ""  # How traits manifest in this chapter
    growth_notes: str = ""  # What changed and why
    ai_assessment: str = ""  # AI-generated analysis from chapter text
    is_ai_generated: bool = False
    created_at: datetime = Field(default_factory=datetime.now)


class LoveInterest(BaseModel):
    """A romantic connection from one character to another.

    Stored on Character.love_interests. The `character_id` points to
    another Character in the project; the other fields describe the bond.
    """
    character_id: str  # ID of the other character
    relationship_type: str = "romantic interest"  # spouse, lover, crush, unrequited, ex-partner, etc.
    status: str = "active"  # active, past, complicated, forbidden, secret, broken-off
    description: str = ""  # Free-text describing the nature of the relationship
    tension: str = ""  # Obstacles, conflicts, stakes in this relationship
    started: str = ""  # When the relationship began (narrative reference or date)


class Character(BaseModel):
    """Character with full details including image, personality, backstory."""
    id: str
    name: str
    character_type: str  # antagonist, protagonist, major, minor
    image_path: Optional[str] = None
    personality: str = ""  # Free-text personality description (legacy + user notes)
    backstory: str = ""
    physical_description: str = ""  # Physical appearance for AI image generation
    social_network: Dict[str, str] = Field(default_factory=dict)  # relationship mapping
    notes: str = ""

    # Structured personality fields
    personality_traits: List[str] = Field(default_factory=list)  # e.g. ["brave", "impulsive"]
    motivations: str = ""  # What drives this character
    fears: str = ""  # What they fear or avoid
    speaking_style: str = ""  # How they talk: dialect, vocabulary, patterns
    emotional_baseline: str = ""  # Default emotional state

    # Story-arc engine (drawn from Truby / Lisa Cron / K.M. Weiland / Save the Cat)
    want: str = ""  # External conscious goal — what they THINK they want
    need: str = ""  # Internal unconscious truth they must embrace to grow
    lie_they_believe: str = ""  # False conviction about self/world driving behaviour
    ghost: str = ""  # Formative past event/wound that created the lie
    character_arc: str = ""  # Arc type: positive change, flat, negative change, fall, corruption, disillusionment

    # Depth (makes them feel real)
    moral_code: str = ""  # Ethical lines they won't cross / what they stand for
    worldview: str = ""  # Philosophical lens — how they see the world
    secret: str = ""  # What they hide from others (or themselves)
    contradictions: str = ""  # Internal inconsistencies that humanise them
    defining_relationship: str = ""  # The bond that shapes them most
    quirks: str = ""  # Distinctive mannerisms, tics, gestures, phrases

    # Love interests — connections to other characters with a described relationship
    love_interests: List[LoveInterest] = Field(default_factory=list)

    # Personality arc — tracks how personality evolves across chapters
    personality_arc: List[PersonalitySnapshot] = Field(default_factory=list)

    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class StoryPromise(BaseModel):
    """A promise/commitment made to readers about the story."""
    id: str
    promise_type: str  # tone, plot, genre, character
    title: str  # Brief summary of the promise
    description: str = ""  # Detailed description
    related_characters: List[str] = Field(default_factory=list)  # For character promises
    created_at: datetime = Field(default_factory=datetime.now)


class PlotEvent(BaseModel):
    """Individual event in the plot structure."""
    id: str
    title: str
    description: str = ""
    outcome: str = ""  # What happens as a result
    stage: str = "rising_action"  # exposition, rising_action, climax, falling_action, resolution
    act: int = 1  # Act number (1-based)
    intensity: int = 50  # 0-100, determines vertical position in pyramid
    sort_order: int = 0  # Order within the stage
    related_characters: List[str] = Field(default_factory=list)
    related_subplots: List[str] = Field(default_factory=list)  # Subplot IDs
    notes: str = ""


class FreytagPyramid(BaseModel):
    """Freytag's dramatic structure for story planning with detailed events."""
    # Legacy text fields (for backwards compatibility)
    exposition: str = ""
    rising_action: str = ""
    climax: str = ""
    falling_action: str = ""
    resolution: str = ""

    # Act configuration
    num_acts: int = 3  # Default to 3-act structure
    act_names: List[str] = Field(default_factory=lambda: ["Act I", "Act II", "Act III"])

    # Detailed events with intensity tracking
    events: List[PlotEvent] = Field(default_factory=list)


class Subplot(BaseModel):
    """Subplot connected to main plot with its own event arc."""
    id: str
    title: str
    description: str
    connection_to_main: str = ""
    related_characters: List[str] = Field(default_factory=list)

    # Subplot events (mirrors main plot structure)
    events: List[PlotEvent] = Field(default_factory=list)
    status: str = "active"  # active, resolved, abandoned


class Theme(BaseModel):
    """A thematic thread the story is exploring.

    Distinct from a plot event (a single beat) and a tension (a
    sustained pressure between forces): a theme is the *meaning*
    layer — what the story is *about* underneath its events.
    Themes shape which beats land, which character arcs feel
    earned, and which subplots feel relevant. The plot AI uses
    them so suggestions don't drift away from the book's
    statement.

    Examples:
      • "Redemption requires confession"
      • "Loyalty has a cost"
      • "Identity survives memory loss"
    """
    id: str
    title: str                       # Short label, e.g. "Cost of loyalty"
    description: str = ""            # What the theme is exploring
    statement: str = ""              # The argument the story makes
                                     # (e.g. "Redemption requires
                                     # confession, not just remorse")
    motifs: List[str] = Field(default_factory=list)
                                     # Recurring images / phrases /
                                     # objects that signal the theme
                                     # (e.g. ["broken mirrors", "frost"])
    related_characters: List[str] = Field(default_factory=list)
                                     # Characters whose arc carries
                                     # this theme
    related_subplots: List[str] = Field(default_factory=list)
                                     # Subplot ids that thread it
    created_at: datetime = Field(default_factory=datetime.now)


class CharacterTension(BaseModel):
    """A sustained dramatic tension that shapes the plot.

    Distinct from PlotEvent (a one-off beat) and StoryPromise (a
    commitment to readers): a tension is a *persistent* dramatic
    force — internal struggle, interpersonal conflict, looming
    external threat — that creates pressure on characters across
    multiple scenes. The plot AI uses these to suggest beats that
    keep the right pressure on the right people at the right time.

    Examples:
      • internal:        "Marcus's grief over his sister's death"
      • interpersonal:   "Lena and Marcus's eroding trust"
      • societal:        "The town's suspicion of outsiders"
      • cosmic:          "The encroaching frost"
    """
    id: str
    title: str
    description: str = ""           # What's at stake; why it matters
    tension_type: str = "interpersonal"  # internal | interpersonal | societal | cosmic
    characters_involved: List[str] = Field(default_factory=list)  # names
    stakes: str = ""                # What happens if it's not resolved
    current_state: str = "rising"   # rising | stable | escalating | resolving | unresolved | resolved
    intensity: int = 50             # 0-100 — relative dramatic weight
    created_at: datetime = Field(default_factory=datetime.now)


class StoryPlanning(BaseModel):
    """Story planning with Freytag pyramid and plot structure."""
    freytag_pyramid: FreytagPyramid = Field(default_factory=FreytagPyramid)
    main_plot: str = ""
    subplots: List[Subplot] = Field(default_factory=list)
    themes: List[str] = Field(default_factory=list)
    promises: List[StoryPromise] = Field(default_factory=list)  # Commitments to readers
    # Sustained dramatic tensions that shape the plot — one of the
    # things the plot AI is asked to weigh when proposing beats /
    # auditing pacing. New field, defaults to empty so existing
    # projects load cleanly.
    tensions: List[CharacterTension] = Field(default_factory=list)
    # Structured themes with description, statement, motifs, and
    # related characters/subplots — sits alongside the legacy
    # ``themes: List[str]`` field for backwards compatibility. Both
    # are surfaced in the plot AI context; the AI prefers the rich
    # form when present. Defaults to empty so old projects load.
    theme_details: List[Theme] = Field(default_factory=list)


class ChapterRevision(BaseModel):
    """Revision history for a chapter.

    Revisions form a tree: every revision can point at its parent via
    ``parent_revision_number``. The first/original revision has
    ``parent_revision_number = None``. Promoting a revision (making it the
    active one) creates a NEW revision that points at the revision being
    promoted, so the prior history is never overwritten.
    """
    revision_number: int
    content: str = ""  # Plain text (loaded on demand from file when folder-based)
    html_content: str = ""  # Rich text HTML snapshot for formatting preservation
    file_path: str = ""  # Relative path to revision file (e.g. "chapters/chapter_001/revision_001.md")
    timestamp: datetime = Field(default_factory=datetime.now)
    notes: str = ""
    word_count: int = 0  # Cached word count for this revision

    # Lineage — parent points at the revision this one was created from.
    # None for the original/root revision. Optional for backwards compat.
    parent_revision_number: Optional[int] = None
    label: str = ""  # Optional user-friendly name (e.g. "Draft 1", "Pre-edit")
    is_original: bool = False  # Marks the root revision (first ever)


class Annotation(BaseModel):
    """Annotation/note attached to a specific line in a chapter."""
    id: str
    line_number: int
    annotation_type: str = "note"  # note, attribution, recommendation
    content: str = ""

    # For attributions - references to other elements
    referenced_type: Optional[str] = None  # character, chapter, myth, worldbuilding, etc.
    referenced_id: Optional[str] = None
    referenced_name: Optional[str] = None

    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class ChapterTodo(BaseModel):
    """Todo item for chapter planning."""
    id: str
    text: str
    completed: bool = False
    priority: str = "normal"  # low, normal, high
    created_at: datetime = Field(default_factory=datetime.now)


class StoryEvent(BaseModel):
    """A story event/beat for chapter planning with arc positioning."""
    id: str
    text: str  # Brief title/name of what happens
    description: str = ""  # Detailed description of the event
    completed: bool = False  # Has this event been written?
    stage: str = "rising"  # exposition, rising, climax, falling, resolution
    arc_position: int = 50  # 0-100, position on the chapter's narrative arc
    order: int = 0  # Order in the event list


class NoteEntry(BaseModel):
    """A single note within a subject."""
    id: str = Field(default_factory=lambda: __import__('uuid').uuid4().hex[:8])
    title: str = ""
    content: str = ""
    collapsed: bool = False

class NoteSubject(BaseModel):
    """A subject/category grouping notes together."""
    id: str = Field(default_factory=lambda: __import__('uuid').uuid4().hex[:8])
    name: str = "General"
    entries: List[NoteEntry] = Field(default_factory=list)


class SubplotNote(BaseModel):
    """A subplot note tracking how a subplot manifests in a specific chapter."""
    id: str = Field(default_factory=lambda: __import__('uuid').uuid4().hex[:8])
    title: str = ""
    content: str = ""  # How this subplot progresses in this chapter
    subplot_id: str = ""  # Optional reference to story-level Subplot ID
    status: str = "active"  # active, resolved, dormant
    collapsed: bool = False


class FeedbackEntry(BaseModel):
    """A single piece of feedback from a source."""
    id: str = Field(default_factory=lambda: __import__('uuid').uuid4().hex[:8])
    title: str = ""
    content: str = ""
    source: str = ""  # e.g. "Beta reader", "Editor", "Workshop", "Self"
    collapsed: bool = False

class ChapterFeedback(BaseModel):
    """All feedback for a chapter."""
    entries: List[FeedbackEntry] = Field(default_factory=list)


class ChapterPlanning(BaseModel):
    """Planning data for a chapter - separate from content."""
    outline: str = ""  # Legacy: text-based outline (auto-generated from events)
    events: List[StoryEvent] = Field(default_factory=list)  # Story events on the arc
    description: str = ""  # Brief description/summary of what happens
    todos: List[ChapterTodo] = Field(default_factory=list)  # Writing tasks for this chapter
    notes: Union[List[NoteSubject], str] = Field(default_factory=list)  # Organized notes by subject
    subplot_notes: List[SubplotNote] = Field(default_factory=list)  # Subplot tracking for this chapter
    feedback: ChapterFeedback = Field(default_factory=ChapterFeedback)  # Reader/editor feedback

    @model_validator(mode='before')
    @classmethod
    def migrate_notes(cls, data):
        """Migrate legacy string notes to the new subject-based format."""
        if isinstance(data, dict):
            notes = data.get('notes')
            if isinstance(notes, str) and notes.strip():
                # Migrate old plain-text notes into a "General" subject
                data['notes'] = [{
                    'id': __import__('uuid').uuid4().hex[:8],
                    'name': 'General',
                    'entries': [{
                        'id': __import__('uuid').uuid4().hex[:8],
                        'title': 'Note',
                        'content': notes
                    }]
                }]
            elif isinstance(notes, str):
                data['notes'] = []
        return data
    scene_list: List[str] = Field(default_factory=list)  # List of scenes in order
    characters_featured: List[str] = Field(default_factory=list)  # Character names/IDs
    locations: List[str] = Field(default_factory=list)  # Locations used
    themes: List[str] = Field(default_factory=list)  # Themes explored
    pov_character: str = ""  # Point of view character
    timeline_position: str = ""  # When this chapter occurs in story timeline
    # Writing style metadata for AI-assisted writing
    tone: str = ""  # Emotional quality/mood (e.g., "dark and brooding", "lighthearted", "tense")
    voice: str = ""  # Narrative voice style (e.g., "sardonic", "lyrical", "matter-of-fact")
    style: str = ""  # Prose style notes (e.g., "short punchy sentences", "flowery descriptions")
    pacing: str = ""  # Pacing notes (e.g., "slow build", "rapid-fire action", "contemplative")

    @property
    def notes_as_text(self) -> str:
        """Flatten organized notes into a readable string for export/AI context."""
        if isinstance(self.notes, str):
            return self.notes
        parts = []
        for subject in self.notes:
            entry_parts = []
            for entry in subject.entries:
                if entry.content.strip():
                    if entry.title.strip():
                        entry_parts.append(f"- {entry.title}: {entry.content.strip()}")
                    else:
                        entry_parts.append(entry.content.strip())
            if entry_parts:
                if len(self.notes) > 1:
                    parts.append(f"[{subject.name}]\n" + "\n".join(entry_parts))
                else:
                    parts.append("\n".join(entry_parts))
        return "\n\n".join(parts)

    @property
    def subplots_as_text(self) -> str:
        """Flatten subplot notes into a readable string for AI context."""
        parts = []
        for sn in self.subplot_notes:
            if sn.content.strip():
                status = f" [{sn.status}]" if sn.status != "active" else ""
                title = sn.title or "Untitled subplot"
                parts.append(f"- {title}{status}: {sn.content.strip()}")
        return "\n".join(parts)


class Chapter(BaseModel):
    """Chapter unit for manuscript."""
    id: str
    number: int
    title: str
    content: str = ""  # Plain text content of active revision
    html_content: str = ""  # Rich text HTML content of active revision
    file_path: Optional[str] = None  # Legacy: flat file path (pre-folder migration)
    folder_path: Optional[str] = None  # Folder path e.g. "chapters/chapter_001"
    active_revision_number: int = 1  # Which revision is currently active
    plan: str = ""  # Legacy: Chapter plan/outline (kept for backward compatibility)
    plan_file_path: Optional[str] = None  # Legacy: path to plan file
    planning: ChapterPlanning = Field(default_factory=ChapterPlanning)
    revisions: List[ChapterRevision] = Field(default_factory=list)
    annotations: List[Annotation] = Field(default_factory=list)
    notes: str = ""  # Legacy notes field
    word_count: int = 0
    # Folder that holds this chapter's chapter_NNN folder. "chapters" for
    # the main manuscript; "subprojects/<id>/chapters" for a subproject.
    # Only consulted until the chapter has a folder_path — after that the
    # root is derived from folder_path so a chapter never changes roots.
    folder_root: str = MAIN_CHAPTERS_ROOT
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    # --- Folder management ---

    def _chapter_root(self) -> str:
        """Folder containing this chapter's chapter_NNN folder."""
        if self.folder_path and "/" in self.folder_path:
            return self.folder_path.rsplit("/", 1)[0]
        return self.folder_root or MAIN_CHAPTERS_ROOT

    def _folder_name(self) -> str:
        """Get folder name based on chapter number."""
        return f"{self._chapter_root()}/chapter_{self.number:03d}"

    def ensure_folder(self, project_dir: Path):
        """Create the chapter folder if it doesn't exist.

        Uses the existing folder_path if set (preserving relocations),
        falling back to generating from the current chapter number.
        """
        if not self.folder_path:
            self.folder_path = self._folder_name()
        folder = project_dir / self.folder_path
        folder.mkdir(parents=True, exist_ok=True)

    def relocate_to_number(self, new_number: int, project_dir: Path) -> bool:
        """Relocate chapter folder on disk when chapter number changes.

        Moves the physical folder and updates all internal path references
        (folder_path, revision file_paths, legacy file_path) so that the
        chapter content is not lost after reordering.

        Args:
            new_number: The new chapter number (1-based)
            project_dir: Root project directory
        Returns:
            True if relocation succeeded or was unnecessary
        """
        import shutil

        old_folder = self.folder_path
        self.number = new_number
        new_folder = self._folder_name()

        if old_folder == new_folder:
            # Number didn't change enough to affect folder name
            return True

        if not old_folder:
            # No folder to move (new chapter or legacy flat-file)
            self.folder_path = new_folder
            return True

        old_path = project_dir / old_folder
        new_path = project_dir / new_folder

        # Move the physical folder if it exists on disk
        if old_path.exists():
            # If the target already exists (e.g. two chapters swapping),
            # move to a temporary name first to avoid collisions.
            if new_path.exists():
                tmp_path = project_dir / f"{self._chapter_root()}/_tmp_relocate_{self.id[:8]}"
                try:
                    shutil.move(str(old_path), str(tmp_path))
                except Exception:
                    return False
                # Store the temp path; the caller must finalize after all
                # chapters have been relocated (see _finalize_relocations)
                self._pending_relocate_tmp = str(tmp_path)
            else:
                new_path.parent.mkdir(parents=True, exist_ok=True)
                try:
                    shutil.move(str(old_path), str(new_path))
                except Exception:
                    return False

        # Update all path references
        self.folder_path = new_folder
        for rev in self.revisions:
            if rev.file_path and old_folder in rev.file_path:
                rev.file_path = rev.file_path.replace(old_folder, new_folder)
        if self.file_path and old_folder in self.file_path:
            self.file_path = self.file_path.replace(old_folder, new_folder)

        return True

    def finalize_relocation(self, project_dir: Path):
        """Complete a pending folder relocation (used after swap operations).

        When two chapters swap positions, both folders need to move through a
        temp directory to avoid overwriting each other. Call this after all
        chapters have been relocated to move temp folders to their final names.
        """
        import shutil
        tmp_path = getattr(self, '_pending_relocate_tmp', None)
        if tmp_path and Path(tmp_path).exists():
            final_path = project_dir / self.folder_path
            final_path.parent.mkdir(parents=True, exist_ok=True)
            if final_path.exists():
                # Safety: don't overwrite — this shouldn't happen
                shutil.rmtree(str(final_path), ignore_errors=True)
            shutil.move(tmp_path, str(final_path))
            del self._pending_relocate_tmp

    def delete_folder(self, project_dir: Path) -> bool:
        """Delete the entire chapter folder from disk."""
        if not self.folder_path:
            return False
        import shutil
        folder = project_dir / self.folder_path
        try:
            if folder.exists():
                shutil.rmtree(folder, ignore_errors=True)
                return True
        except (FileNotFoundError, OSError):
            # Folder may not exist yet (unsaved chapter) or be on
            # an external drive with filesystem timing issues
            pass
        return False

    # --- Revision management ---

    def add_revision(self, notes: str = "", html_content: str = "",
                     content: str = "", project_dir: Path = None):
        """Create a new revision from current content (or provided content).

        Args:
            notes: Optional revision notes
            html_content: Optional HTML content
            content: Content for the revision (defaults to self.content)
            project_dir: If provided, saves revision file to disk
        """
        rev_content = content or self.content
        rev_html = html_content or self.html_content
        rev_num = len(self.revisions) + 1
        rev_file = f"{self.folder_path}/revision_{rev_num:03d}.md" if self.folder_path else ""

        revision = ChapterRevision(
            revision_number=rev_num,
            content=rev_content,
            html_content=rev_html,
            file_path=rev_file,
            notes=notes,
            word_count=len(rev_content.split()) if rev_content else 0
        )
        self.revisions.append(revision)
        self.active_revision_number = rev_num

        # Save revision file to disk
        if project_dir and rev_file:
            self.ensure_folder(project_dir)
            full_path = project_dir / rev_file
            safe_store.write_text(full_path, rev_content)

        return revision

    def create_blank_revision(self, project_dir: Path = None, notes: str = "Blank revision"):
        """Create an empty revision for starting a fresh rewrite."""
        return self.add_revision(notes=notes, content="", html_content="",
                                 project_dir=project_dir)

    def set_active_revision(self, revision_number: int, project_dir: Path = None):
        """Switch the active revision. Loads content from that revision."""
        for rev in self.revisions:
            if rev.revision_number == revision_number:
                self.active_revision_number = revision_number
                # Load content from file if available, else from in-memory
                if project_dir and rev.file_path:
                    loaded = self.load_revision_content(project_dir, revision_number)
                    if loaded is not None:
                        self.content = loaded
                        rev.content = loaded
                else:
                    self.content = rev.content
                self.html_content = rev.html_content
                self.word_count = len(self.content.split()) if self.content else 0
                return True
        return False

    def load_revision_content(self, project_dir: Path, revision_number: int) -> Optional[str]:
        """Read a specific revision file from disk."""
        for rev in self.revisions:
            if rev.revision_number == revision_number:
                if rev.file_path:
                    full_path = project_dir / rev.file_path
                    if full_path.exists():
                        return full_path.read_text(encoding='utf-8')
                return rev.content
        return None

    def save_active_revision_to_file(self, project_dir: Path) -> bool:
        """Save the active revision's content to its file.

        Before writing, copies the existing file to working_backup.md so the
        user can revert to the previous save.
        """
        self.ensure_folder(project_dir)

        # Sync ALL revision file_paths to current folder_path.
        for rev in self.revisions:
            rev.file_path = f"{self.folder_path}/revision_{rev.revision_number:03d}.md"

        for rev in self.revisions:
            if rev.revision_number == self.active_revision_number:
                full_path = project_dir / rev.file_path
                full_path.parent.mkdir(parents=True, exist_ok=True)

                # Create working backup from the file currently on disk
                self._save_working_backup(project_dir, full_path)

                rev.content = self.content
                rev.html_content = self.html_content
                rev.word_count = len(self.content.split()) if self.content else 0
                safe_store.write_text_if_changed(full_path, self.content)
                return True
        return False

    _MAX_BACKUPS = 3

    def _save_working_backup(self, project_dir: Path, current_file: Path):
        """Copy the existing revision file to a timestamped backup.

        Keeps the most recent _MAX_BACKUPS copies, the first copy of each
        of the last fourteen days, and the last copy with text when the
        chapter is being blanked (``chapter_backups.to_remove``). Files are
        named ``backup_YYYYMMDD_HHMMSS.md`` inside the chapter folder, with
        ``_2``, ``_3`` … for later copies in the same second
        (``chapter_backups.new_path``, D.12), so no copy is written over.
        Also migrates the old single ``working_backup.md`` if present.
        """
        if not current_file.exists():
            return
        try:
            from src.models.chapter_backups import copy_new, new_path
            backup_dir = project_dir / self.folder_path

            # Migrate legacy single-file backup → timestamped (never onto
            # an existing copy: D.12)
            legacy = backup_dir / "working_backup.md"
            if legacy.exists():
                legacy_stat = legacy.stat()
                legacy_dt = datetime.fromtimestamp(legacy_stat.st_mtime)
                legacy.rename(new_path(backup_dir, legacy_dt))

            # Only create if content actually differs from the most recent backup
            existing_backups = self._list_backups(project_dir)
            if existing_backups:
                latest = existing_backups[0][1]  # Most recent path
                if latest.exists():
                    latest_text = latest.read_text(encoding='utf-8')
                    current_text = current_file.read_text(encoding='utf-8')
                    if latest_text == current_text:
                        return  # No change since last backup

            # A name no copy has, so two saves in one second keep two
            # copies (D.12; the second used to write over the first).
            copy_new(current_file, backup_dir, datetime.now())

            # Prune: keep the newest few, the first of each recent day, and
            # the last copy with text when the chapter is being blanked.
            from src.models.chapter_backups import to_remove
            all_backups = self._list_backups(project_dir)
            for old_path in to_remove(all_backups,
                                      saving_empty=not (self.content or "").strip()):
                try:
                    old_path.unlink()
                except OSError:
                    pass
        except Exception:
            pass  # Non-fatal — don't block the save

    def _list_backups(self, project_dir: Path) -> list:
        """List timestamped backups, newest first.

        Returns:
            List of (datetime, Path) tuples sorted newest-first.
        """
        if not self.folder_path:
            return []
        backup_dir = project_dir / self.folder_path
        backups = []
        from src.models.chapter_backups import parse_name
        for f in backup_dir.glob("backup_*.md"):
            # backup_YYYYMMDD_HHMMSS.md, or …_N.md for a later copy in the
            # same second (D.12); any other name is not a copy.
            dt = parse_name(f.stem)
            if dt is not None:
                backups.append((dt, f))
        backups.sort(key=lambda x: x[0], reverse=True)
        return backups

    def get_backup_timestamps(self, project_dir: Path) -> list:
        """Get timestamps of available backups, newest first.

        Returns:
            List of datetime objects.
        """
        return [dt for dt, _ in self._list_backups(project_dir)]

    def revert_to_backup(self, project_dir: Path, timestamp: datetime = None) -> bool:
        """Revert this chapter's content to a backup.

        Args:
            project_dir: Project root directory.
            timestamp: Which backup to revert to.  If None, uses the most recent.

        Returns:
            True if the revert succeeded.
        """
        backups = self._list_backups(project_dir)
        if not backups:
            return False

        if timestamp is None:
            target_path = backups[0][1]
        else:
            target_path = None
            for dt, path in backups:
                if dt == timestamp:
                    target_path = path
                    break
            if not target_path:
                return False

        try:
            backup_content = target_path.read_text(encoding='utf-8')
            self.content = backup_content
            self.word_count = len(backup_content.split()) if backup_content else 0
            # Save the reverted content to the active revision file
            self.save_active_revision_to_file(project_dir)
            return True
        except Exception:
            return False

    # --- File I/O (folder-based, with legacy fallback) ---

    def save_content_to_file(self, project_dir: Path) -> bool:
        """Save chapter content to folder-based revision files."""
        # Use existing folder_path if already set (preserves relocations),
        # otherwise generate from current chapter number.
        if not self.folder_path:
            self.folder_path = self._folder_name()
        self.ensure_folder(project_dir)

        # Sync all revision file_paths to current folder_path
        for rev in self.revisions:
            rev.file_path = f"{self.folder_path}/revision_{rev.revision_number:03d}.md"

        # If no revisions exist yet, create the first one from current content
        if not self.revisions:
            self.add_revision(notes="Initial", project_dir=project_dir)
        else:
            # Save active revision content to file
            self.save_active_revision_to_file(project_dir)
            # A.61 (8 Dec): a draft made before the chapter had a folder holds its
            # text in memory only; write it, or the next open finds it empty
            for rev in self.revisions:
                if rev.revision_number == self.active_revision_number or not rev.content:
                    continue
                path = project_dir / rev.file_path
                if not path.exists():
                    safe_store.write_text(path, rev.content)

        # Save chapter outline inside chapter folder. The outline panel
        # (and any AI-generated outline) writes to ``planning.outline``;
        # mirror that into the legacy ``chapter.plan`` field so older
        # code paths still see the same text, and write to ``plan.md``
        # so the outline travels as a per-chapter file alongside the
        # prose. When ``planning.outline`` is empty but the legacy
        # ``chapter.plan`` has content, preserve the legacy file as-is
        # for back-compat (don't clobber).
        # When BOTH planning.outline and the legacy plan field are
        # empty, the user has explicitly cleared the outline (e.g.
        # via "Clear Plot Arc" in the chapter planner). Truncate the
        # on-disk plan.md so the next load doesn't re-hydrate
        # planning.outline from a stale file.
        outline_text = (self.planning.outline or "").strip()
        plan_path = project_dir / self.folder_path / "plan.md"
        if outline_text:
            self.plan = outline_text  # keep legacy field in sync
            safe_store.write_text_if_changed(plan_path, outline_text)
        elif self.plan:
            safe_store.write_text_if_changed(plan_path, self.plan)
        else:
            # Explicit clear — write an empty file so the on-disk
            # state matches the in-memory cleared state.
            if plan_path.exists():
                safe_store.write_text_if_changed(plan_path, "")

        # Update legacy file_path to point to active revision for compat
        active_rev = self._get_active_revision()
        if active_rev:
            self.file_path = active_rev.file_path

        return True

    def load_content_from_file(self, project_dir: Path) -> bool:
        """Load chapter content from folder-based revision files."""
        # Try folder-based loading first
        if self.folder_path:
            active_rev = self._get_active_revision()
            if active_rev and active_rev.file_path:
                full_path = project_dir / active_rev.file_path
                if full_path.exists():
                    self.content = full_path.read_text(encoding='utf-8')
                    self.word_count = len(self.content.split()) if self.content else 0
                    return True

                # Revision path may be stale after a crash during chapter move.
                # Try deriving the expected path from current folder_path.
                expected_path = project_dir / self.folder_path / f"revision_{active_rev.revision_number:03d}.md"
                if expected_path.exists():
                    self.content = expected_path.read_text(encoding='utf-8')
                    self.word_count = len(self.content.split()) if self.content else 0
                    # Fix the stale path
                    active_rev.file_path = f"{self.folder_path}/revision_{active_rev.revision_number:03d}.md"
                    return True

            # Last resort: scan the folder for any revision file
            folder = project_dir / self.folder_path
            if folder.exists():
                for rev_file in sorted(folder.glob("revision_*.md"), reverse=True):
                    content = rev_file.read_text(encoding='utf-8')
                    if content and content.strip():
                        self.content = content
                        self.word_count = len(self.content.split())
                        return True

        # Legacy fallback: flat file
        if self.file_path:
            full_path = project_dir / self.file_path
            if full_path.exists():
                self.content = full_path.read_text(encoding='utf-8')
                self.word_count = len(self.content.split()) if self.content else 0
                return True

        return False

    def load_plan_from_file(self, project_dir: Path) -> bool:
        """Load chapter plan from file (and migrate to planning.outline).

        Reads the per-chapter ``plan.md`` (or the legacy flat
        ``plan_file_path``) into ``self.plan``. If
        ``planning.outline`` is empty after the read, the loaded
        text is mirrored there as well so the AI-Assistant outline
        panel picks up legacy outlines automatically — this is the
        backwards-compatibility migration for projects that were
        last edited before the outline-panel landed.
        """
        loaded = False
        # Try folder-based first
        if self.folder_path:
            plan_path = project_dir / self.folder_path / "plan.md"
            if plan_path.exists():
                self.plan = plan_path.read_text(encoding='utf-8')
                loaded = True

        # Legacy fallback
        if not loaded and self.plan_file_path:
            full_path = project_dir / self.plan_file_path
            if full_path.exists():
                self.plan = full_path.read_text(encoding='utf-8')
                loaded = True

        # Backwards-compat migration — if the new structured outline
        # field is empty but we just loaded legacy plan text, surface
        # it as the canonical outline. Strip whitespace so a file with
        # only blank lines doesn't masquerade as content.
        if (self.plan and self.plan.strip()
                and not (self.planning.outline or "").strip()):
            self.planning.outline = self.plan

        return loaded

    def _get_active_revision(self) -> Optional[ChapterRevision]:
        """Get the active revision object."""
        for rev in self.revisions:
            if rev.revision_number == self.active_revision_number:
                return rev
        # Fallback: return last revision
        if self.revisions:
            return self.revisions[-1]
        return None

    # --- Revision lineage & promotion ---

    def _next_revision_number(self) -> int:
        """Return the next unused revision number for this chapter."""
        if not self.revisions:
            return 1
        return max(r.revision_number for r in self.revisions) + 1

    def promote_revision(self, revision_number: int,
                         label: str = "") -> Optional[ChapterRevision]:
        """Promote a past revision by COPYING it into a new revision.

        The original revision stays untouched. A new revision is created
        whose content/html matches the source, with ``parent_revision_number``
        pointing at the source. The chapter's active_revision_number is
        updated to the new revision and chapter.content is synced to it.

        Returns the new revision, or None if the source wasn't found.
        """
        from copy import deepcopy
        source = next((r for r in self.revisions
                       if r.revision_number == revision_number), None)
        if source is None:
            return None

        new_num = self._next_revision_number()
        new_rev = ChapterRevision(
            revision_number=new_num,
            content=source.content,
            html_content=source.html_content,
            file_path="",  # Will be re-derived when saved to disk
            notes=f"Promoted from revision {revision_number}" + (
                f" — {source.label}" if source.label else ""),
            word_count=source.word_count,
            parent_revision_number=source.revision_number,
            label=label,
            is_original=False,
        )
        self.revisions.append(new_rev)
        self.active_revision_number = new_num
        self.content = source.content
        self.html_content = source.html_content
        self.word_count = source.word_count
        self.updated_at = datetime.now()
        return new_rev

    def mark_root_revision(self):
        """Flag the earliest revision as `is_original=True` if not already."""
        if not self.revisions:
            return
        ordered = sorted(self.revisions, key=lambda r: r.revision_number)
        if not any(r.is_original for r in self.revisions):
            ordered[0].is_original = True

    # --- Migration ---

    def migrate_to_folder(self, project_dir: Path):
        """Migrate from old flat-file format to folder-based format.

        Moves chapter_NNN.md → chapter_NNN/revision_001.md
        Moves plans/chapter_NNN_plan.md → chapter_NNN/plan.md
        Migrates any in-memory revisions to files.
        """
        import shutil

        self.folder_path = self._folder_name()
        self.ensure_folder(project_dir)
        folder = project_dir / self.folder_path

        # Move main content file into folder as revision_001
        if self.file_path:
            old_content_path = project_dir / self.file_path
            if old_content_path.exists():
                new_path = folder / "revision_001.md"
                if not new_path.exists():
                    shutil.move(str(old_content_path), str(new_path))
                    print(f"  Migrated {self.file_path} -> {self.folder_path}/revision_001.md")

        # Move plan file into folder
        if self.plan_file_path:
            old_plan_path = project_dir / self.plan_file_path
            if old_plan_path.exists():
                new_plan = folder / "plan.md"
                if not new_plan.exists():
                    shutil.move(str(old_plan_path), str(new_plan))
                    print(f"  Migrated {self.plan_file_path} -> {self.folder_path}/plan.md")

        # Create revision entry if none exist
        if not self.revisions:
            rev_file = f"{self.folder_path}/revision_001.md"
            wc = len(self.content.split()) if self.content else 0
            self.revisions.append(ChapterRevision(
                revision_number=1,
                content=self.content,
                html_content=self.html_content,
                file_path=rev_file,
                notes="Migrated from legacy format",
                word_count=wc
            ))
        else:
            # Migrate in-memory revisions to files
            for rev in self.revisions:
                rev_file = f"{self.folder_path}/revision_{rev.revision_number:03d}.md"
                rev.file_path = rev_file
                full_path = project_dir / rev_file
                if not full_path.exists() and rev.content:
                    safe_store.write_text(full_path, rev.content)
                rev.word_count = len(rev.content.split()) if rev.content else 0

        self.active_revision_number = max(r.revision_number for r in self.revisions)
        self.file_path = f"{self.folder_path}/revision_{self.active_revision_number:03d}.md"
        self.word_count = len(self.content.split()) if self.content else 0


class Manuscript(BaseModel):
    """Manuscript containing chapters."""
    title: str = "Untitled Manuscript"
    author: str = ""
    chapters: List[Chapter] = Field(default_factory=list)
    total_word_count: int = 0
    # Where this manuscript's chapter folders live (see MAIN_CHAPTERS_ROOT).
    folder_root: str = MAIN_CHAPTERS_ROOT
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    def adopt_chapters(self) -> None:
        """Point chapters at this manuscript's folder root.

        Chapters that already have a folder keep the root of that folder
        (moving it would risk clobbering another manuscript's files);
        folderless chapters — e.g. ones just created by the UI — take
        this manuscript's root so their first save lands in the right place.
        """
        for ch in self.chapters:
            if ch.folder_path:
                ch.folder_root = ch._chapter_root()
            else:
                ch.folder_root = self.folder_root


class Subproject(BaseModel):
    """A novella (or other sub-work) set in the project's shared universe.

    Worldbuilding, characters, plot planning and the rest stay on the
    WriterProject and are shared; each subproject owns only its own
    manuscript (chapters, revisions, chapter planning).
    """
    id: str
    name: str
    description: str = ""
    kind: str = "novella"
    manuscript: Manuscript = Field(default_factory=Manuscript)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    @property
    def chapters_root(self) -> str:
        return f"{SUBPROJECTS_DIR}/{self.id}/chapters"


class ManuscriptDraft(BaseModel):
    """A complete alternate version of the manuscript.

    Drafts let writers explore parallel versions of their book. The main
    `WriterProject.manuscript` is the live editor working copy. Additional
    drafts are stored in `WriterProject.drafts` and can be edited in a
    secondary editor window without disturbing the main manuscript.

    Chapter content is stored INLINE in the draft's chapter objects (not
    on disk), keeping draft files self-contained inside the project JSON.
    """
    id: str
    name: str  # User-friendly label, e.g. "Mystery rewrite", "Draft 2"
    description: str = ""
    chapters: List[Chapter] = Field(default_factory=list)
    parent_draft_id: Optional[str] = None  # forked from this draft, if any
    # Which manuscript this draft belongs to: None = main, otherwise a
    # Subproject id. Older drafts have no value and belong to main.
    subproject_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class GeneratedImage(BaseModel):
    """Generated image for cover art or scene visualization."""
    id: str
    image_path: str
    prompt: str
    image_type: str  # cover, character, scene
    display_name: Optional[str] = None  # User-assigned name (overrides default display)
    associated_id: Optional[str] = None  # character ID or chapter ID
    created_at: datetime = Field(default_factory=datetime.now)


class AgentContact(BaseModel):
    """Literary agent or publisher contact."""
    id: str
    name: str
    agency: str = ""
    email: str = ""
    phone: str = ""
    notes: str = ""
    submissions: List[Dict] = Field(default_factory=list)  # submission history


class StoryMemoryEntry(BaseModel):
    """A decision the writer settled ("Tobin doesn't know about the
    schedule"), shown to every AI tool so it isn't forgotten."""
    id: str = Field(default_factory=lambda: __import__("uuid").uuid4().hex[:10])
    text: str
    pinned: bool = False               # always included in AI prompts
    status: str = "active"             # active | suggested (proposed, not yet accepted)
    source: str = ""                   # chat | suggestions | rephrase | critique | manual
    created_at: datetime = Field(default_factory=datetime.now)


class StyleRule(BaseModel):
    """One line of the writer's personal style sheet ("always cuts *very*",
    "*grey*, not *gray*", "*vethari* is a word"). The checks and the AI
    judges read it so the same false alarm doesn't come back."""
    id: str = Field(default_factory=lambda: __import__("uuid").uuid4().hex[:10])
    text: str                          # as shown to the writer
    kind: str = "note"                 # allow | prefer | avoid | keep | note
    subject: str = ""                  # the word, phrase or style kind it's about
    replacement: str = ""              # prefer: use this instead of ``subject``
    status: str = "active"             # active | suggested
    source: str = ""                   # manual | learned | ask
    created_at: datetime = Field(default_factory=datetime.now)


class ProjectDictionary(BaseModel):
    """Custom dictionary for project-specific terms."""
    words: List[str] = Field(default_factory=list)
    definitions: Dict[str, str] = Field(default_factory=dict)


class ProjectSummary(BaseModel):
    """AI-generated condensed summaries of project data for context.

    These summaries are automatically generated and updated when project data changes.
    They provide concise context for AI assistants without overwhelming token limits.
    """
    plot_summary: str = ""  # Condensed plot outline (max ~500 words)
    character_summary: str = ""  # Key character descriptions (max ~500 words)
    worldbuilding_summary: str = ""  # Essential worldbuilding details (max ~500 words)
    themes_summary: str = ""  # Core themes and motifs (max ~200 words)

    # Metadata for tracking freshness
    last_updated: datetime = Field(default_factory=datetime.now)
    source_hash: str = ""  # Hash of source data to detect changes

    def needs_update(self, current_hash: str) -> bool:
        """Check if summary needs regeneration based on source data hash."""
        return self.source_hash != current_hash

    def is_empty(self) -> bool:
        """Check if summary has been generated."""
        return not (self.plot_summary or self.character_summary or self.worldbuilding_summary)


class ProseProfile(BaseModel):
    """Target prose profile for the project — tone, style, voice, genre.

    N.14: point of view, comparable authors and "do not write" rules are
    kept as extra fields (``src/data/prose_extras.py``), written only once
    the writer has used them, so an older project saves byte for byte; an
    older app keeps them (extra fields are allowed)."""
    model_config = ConfigDict(extra="allow")
    tone: str = ""  # e.g. "dark, tense, foreboding"
    style: str = ""  # e.g. "minimalist, cinematic, short punchy sentences"
    voice: str = ""  # e.g. "sardonic first-person, unreliable narrator"
    genre: str = ""  # e.g. "noir thriller, southern gothic"
    notes: str = ""  # freeform additional guidance


class WriterProject(BaseModel):
    """Root project model encapsulating all writer work."""
    # Keep top-level fields this version doesn't know (written by a newer
    # version) so saving here doesn't delete them.
    model_config = ConfigDict(extra="allow")

    schema_version: int = CURRENT_SCHEMA_VERSION
    name: str
    description: str = ""
    project_path: Optional[str] = None

    # Core sections
    worldbuilding: WorldBuilding = Field(default_factory=WorldBuilding)
    characters: List[Character] = Field(default_factory=list)
    story_planning: StoryPlanning = Field(default_factory=StoryPlanning)
    manuscript: Manuscript = Field(default_factory=Manuscript)
    generated_images: List[GeneratedImage] = Field(default_factory=list)
    agent_contacts: List[AgentContact] = Field(default_factory=list)
    dictionary: ProjectDictionary = Field(default_factory=ProjectDictionary)

    # Decisions the writer settled, used by every AI tool (Story memory).
    story_memory: List[StoryMemoryEntry] = Field(default_factory=list)

    # The writer's personal style sheet, learned and edited (see StyleRule).
    style_sheet: List[StyleRule] = Field(default_factory=list)

    # Alternate manuscript drafts (the main `manuscript` field stays the
    # live working copy). Each draft is a self-contained snapshot the
    # user can open and edit in a secondary window.
    drafts: List[ManuscriptDraft] = Field(default_factory=list)

    # Prose profile — target tone, style, voice, genre
    prose_profile: ProseProfile = Field(default_factory=ProseProfile)

    # AI-generated summaries for efficient context
    ai_summary: ProjectSummary = Field(default_factory=ProjectSummary)

    # Video Studio — scene cards + hops + generated clip metadata.
    # Optional so projects created before the studio module landed
    # load cleanly; created on first use by the studio widget.
    video_studio: Optional["VideoStudio"] = None

    # Subprojects — novellas sharing this project's worldbuilding,
    # characters and planning. ``manuscript`` above always holds the
    # ACTIVE manuscript (main or a subproject's) so existing code edits
    # whatever the writer has open; on disk ``manuscript`` is always
    # the main one, keeping old files and old app versions compatible.
    subprojects: List[Subproject] = Field(default_factory=list)
    active_subproject_id: Optional[str] = None  # None = main manuscript

    # Metadata
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    # Always points at the main manuscript object, whichever is active.
    _main_manuscript: Optional[Manuscript] = PrivateAttr(default=None)
    # Format version of the file this project was loaded from (None for
    # projects created in memory) and whether its pre-upgrade backup
    # has been written.
    _loaded_schema_version: Optional[int] = PrivateAttr(default=None)
    _upgrade_backup_done: bool = PrivateAttr(default=False)
    # Folders a completed move/drop couldn't remove (shown to the user).
    _cleanup_leftovers: List[str] = PrivateAttr(default_factory=list)
    # What the last save could not write beside the project file (src/ui/leaving.py).
    _side_not_written: List[str] = PrivateAttr(default_factory=list)
    # J.5: a plot for each subproject (src/models/subproject_plots.py).
    # ``story_planning`` is the open subproject's plot; on disk it is
    # always the first subproject's, the others' are in <project>.plots.json.
    _first_plot: Optional[StoryPlanning] = PrivateAttr(default=None)
    _own_plots: Dict[str, StoryPlanning] = PrivateAttr(default_factory=dict)
    _plot_shared: Dict[str, bool] = PrivateAttr(default_factory=dict)
    _plot_holder: Optional[str] = PrivateAttr(default=None)
    _plots_newer: bool = PrivateAttr(default=False)
    # B.1: a Studio for each subproject (src/models/subproject_studios.py).
    # ``video_studio`` is the open subproject's Studio; on disk it holds
    # every card of every Studio (the merge); <project>.studios.json says
    # which subproject a card belongs to and each own Studio's look.
    _studios: Optional[Dict[str, Any]] = PrivateAttr(default=None)
    _shared_studio: Optional[Any] = PrivateAttr(default=None)
    _studio_holder: Optional[str] = PrivateAttr(default=None)
    _studio_entries: Optional[Dict[str, Any]] = PrivateAttr(default=None)
    _loose_hops: Optional[List[Any]] = PrivateAttr(default=None)
    _studios_newer: bool = PrivateAttr(default=False)

    def model_post_init(self, __context) -> None:
        # ``manuscript`` arrives as the main manuscript (canonical form);
        # re-apply the saved active subproject, if it still exists.
        self._main_manuscript = self.manuscript
        self._first_plot, self._plot_holder = self.story_planning, None   # J.5
        from src.models import subproject_studios; subproject_studios._ensure(self)   # B.1
        target = self.active_subproject_id
        self.active_subproject_id = None
        self._normalize_manuscript_roots()
        if target and self.get_subproject(target) is not None:
            self.activate_subproject(target)

    # --- Subprojects ---

    def get_subproject(self, subproject_id: Optional[str]) -> Optional[Subproject]:
        if not subproject_id:
            return None
        return next((sp for sp in self.subprojects if sp.id == subproject_id), None)

    def get_active_subproject(self) -> Optional[Subproject]:
        return self.get_subproject(self.active_subproject_id)

    def _sync_active_manuscript(self) -> None:
        """Re-establish the active-manuscript invariants.

        Callers may assign ``project.manuscript`` directly (legacy code,
        imports). A brand-new Manuscript object is adopted as the active
        one. An object belonging to a DIFFERENT scope is refused, since
        adopting it would make two scopes share one chapter list.
        """
        if self._main_manuscript is None:
            self._main_manuscript = self.manuscript
        sp = self.get_active_subproject()
        if self.active_subproject_id is not None and sp is None:
            # Active subproject vanished from the list — fall back to main.
            self.manuscript = self._main_manuscript
            self.active_subproject_id = None
            return
        expected = sp.manuscript if sp else self._main_manuscript
        if self.manuscript is expected:
            return
        others = [self._main_manuscript] + [s.manuscript for s in self.subprojects]
        if any(self.manuscript is m for m in others):
            print("[subprojects] Refusing cross-scope manuscript assignment; "
                  "restoring the active manuscript.")
            self.manuscript = expected
        elif sp is not None:
            sp.manuscript = self.manuscript
        else:
            self._main_manuscript = self.manuscript

    def _normalize_manuscript_roots(self) -> None:
        main = self._main_manuscript if self._main_manuscript is not None else self.manuscript
        main.folder_root = MAIN_CHAPTERS_ROOT
        main.adopt_chapters()
        for sp in self.subprojects:
            sp.manuscript.folder_root = sp.chapters_root
            sp.manuscript.adopt_chapters()

    def get_main_manuscript(self) -> Manuscript:
        self._sync_active_manuscript()
        return self._main_manuscript

    def get_manuscript_for(self, subproject_id: Optional[str]) -> Optional[Manuscript]:
        """Manuscript for a scope: None = main, else a subproject id."""
        if subproject_id is None:
            return self.get_main_manuscript()
        sp = self.get_subproject(subproject_id)
        return sp.manuscript if sp else None

    def iter_manuscripts(self) -> List[Tuple[Optional[str], Manuscript]]:
        """All manuscripts as (scope, manuscript) — main first."""
        self._sync_active_manuscript()
        return ([(None, self._main_manuscript)]
                + [(sp.id, sp.manuscript) for sp in self.subprojects])

    def find_chapter_with_scope(self, chapter_id: str) -> Tuple[Optional[str], Optional[Chapter]]:
        """Find a chapter by id in ANY manuscript (active one first).

        Lets late-arriving edits (AI results, outline-panel flushes) land
        on the chapter they were made for even after the writer switched
        to another subproject.
        """
        if not chapter_id:
            return None, None
        ordered = sorted(self.iter_manuscripts(),
                         key=lambda sm: sm[1] is not self.manuscript)
        for scope, ms in ordered:
            for ch in ms.chapters:
                if ch.id == chapter_id:
                    return scope, ch
        return None, None

    def find_chapter(self, chapter_id: str) -> Optional[Chapter]:
        return self.find_chapter_with_scope(chapter_id)[1]

    def scope_label(self, subproject_id: Optional[str]) -> str:
        """Display name of a manuscript scope (None = main)."""
        if subproject_id is None:
            return self.get_main_manuscript().title or "Main manuscript"
        sp = self.get_subproject(subproject_id)
        return sp.name if sp else subproject_id

    def all_chapters(self) -> List[Tuple[Optional[str], Chapter]]:
        """Every chapter in every manuscript as (scope, chapter), main
        first then subprojects in tab order — the project's reading order."""
        return [(scope, ch) for scope, ms in self.iter_manuscripts()
                for ch in ms.chapters]

    def chapter_label(self, scope: Optional[str], chapter: Chapter) -> str:
        """Chapter title, prefixed with its manuscript when the project has
        subprojects (titles like "Chapter 1" repeat across novellas)."""
        title = chapter.title or f"Chapter {chapter.number}"
        if not self.subprojects:
            return title
        return f"{self.scope_label(scope)} › {title}"

    def chapter_texts(self, *, all_manuscripts: bool = True) -> Dict[str, str]:
        """Chapter prose keyed by a unique label, loading from disk when
        not in memory.

        ``all_manuscripts=True`` (worldbuilding / character analysis) spans
        the main manuscript and every subproject; False uses only the
        manuscript in focus. Keys are unique, so chapters sharing a title
        never overwrite each other.
        """
        project_dir = Path(self.project_path).parent if self.project_path else None
        pairs = (self.all_chapters() if all_manuscripts else
                 [(self.active_subproject_id, ch) for ch in self.manuscript.chapters])
        out: Dict[str, str] = {}
        for scope, ch in pairs:
            if not ch.content and project_dir and (ch.folder_path or ch.file_path):
                try:
                    ch.load_content_from_file(project_dir)
                except Exception:
                    pass
            if not ch.content:
                continue
            label = self.chapter_label(scope, ch)
            key, n = label, 2
            while key in out:
                key, n = f"{label} ({n})", n + 1
            out[key] = ch.content
        return out

    def activate_subproject(self, subproject_id: Optional[str]) -> bool:
        """Make a subproject (or main, with None) the active manuscript.

        Only object pointers move; no chapter data is copied, so nothing
        can be overwritten. Returns True if the active scope changed.
        """
        self._sync_active_manuscript()
        if subproject_id == self.active_subproject_id:
            return False
        if subproject_id is None:
            self.manuscript = self._main_manuscript
        else:
            sp = self.get_subproject(subproject_id)
            if sp is None:
                raise KeyError(f"No subproject with id {subproject_id!r}")
            self.manuscript = sp.manuscript
        self.active_subproject_id = subproject_id
        self._normalize_manuscript_roots()
        from src.models import subproject_plots; subproject_plots.swap(self, subproject_id)   # J.5
        from src.models import subproject_studios; subproject_studios.swap(self, subproject_id)   # B.1
        return True

    def create_subproject(self, name: str, description: str = "",
                          kind: str = "novella") -> Subproject:
        """Add a new, empty subproject. Does not activate it."""
        import uuid as _uuid
        self._sync_active_manuscript()
        existing = {sp.id for sp in self.subprojects}
        sp_id = _uuid.uuid4().hex[:8]
        while sp_id in existing:
            sp_id = _uuid.uuid4().hex[:8]
        sp = Subproject(id=sp_id, name=name, description=description, kind=kind)
        sp.manuscript = Manuscript(title=name,
                                   author=self._main_manuscript.author,
                                   folder_root=sp.chapters_root)
        self.subprojects.append(sp)
        from src.models import subproject_plots; subproject_plots.give_own(self, sp.id)   # J.5: its own, empty
        from src.models import subproject_studios; subproject_studios.give_own(self, sp.id)   # B.1: its own, empty
        return sp

    def rename_subproject(self, subproject_id: Optional[str], name: str) -> bool:
        """Rename a subproject (None renames the main manuscript)."""
        name = (name or "").strip()
        if not name:
            return False
        if subproject_id is None:
            self.get_main_manuscript().title = name
            return True
        sp = self.get_subproject(subproject_id)
        if sp is None:
            return False
        sp.name = name
        sp.manuscript.title = name
        sp.updated_at = datetime.now()
        return True

    def delete_subproject(self, subproject_id: str,
                          project_dir: Optional[Path] = None, *,
                          permanently: bool = False,
                          project_file: Optional[str] = None) -> bool:
        """Drop a subproject, its chapters and its drafts.

        By default its folder is moved to ``subprojects/_deleted/`` so it
        can be recovered by hand; ``permanently=True`` erases it.

        With ``project_file`` the project is saved *before* any folder is
        touched, so a crash can never leave the project file pointing at
        a subproject whose files are gone. (``project_dir`` defaults to
        the project file's folder.)
        """
        sp = self.get_subproject(subproject_id)
        if sp is None:
            return False
        if project_file and project_dir is None:
            project_dir = Path(project_file).parent
        was_active = self.active_subproject_id == subproject_id
        before_subprojects, before_drafts = list(self.subprojects), list(self.drafts)
        if was_active:
            self.activate_subproject(None)
        self.subprojects = [s for s in self.subprojects if s.id != subproject_id]
        self.drafts = [d for d in self.drafts if d.subproject_id != subproject_id]
        from src.models import subproject_studios; subproject_studios.resplit(self)   # B.1: its cards to the shared
        if project_file:
            try:
                self.save_project(project_file)
            except Exception:
                # Nothing on disk changed — put the subproject back.
                self.subprojects, self.drafts = before_subprojects, before_drafts
                self._normalize_manuscript_roots()
                subproject_studios.resplit(self)   # B.1: its Studio back
                if was_active:
                    self.activate_subproject(subproject_id)
                raise
        self._cleanup_leftovers = []
        if project_dir and _SAFE_SUBPROJECT_ID.match(subproject_id):
            import shutil
            src = Path(project_dir) / SUBPROJECTS_DIR / subproject_id
            if src.is_dir():
                # The drop is already saved; a file-system hiccup from here
                # on is reported, not raised, so the UI never claims a
                # completed drop failed.
                try:
                    if permanently:
                        removed = _remove_tree(src)
                    else:
                        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                        dest = Path(project_dir) / SUBPROJECTS_DIR / "_deleted" / f"{subproject_id}_{ts}"
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(src), str(dest))
                        removed = not src.exists()
                except OSError as e:
                    print(f"  Warning: could not remove {src}: {e}")
                    removed = False
                if not removed:
                    self._cleanup_leftovers.append(str(src))
            apple_double = src.with_name(f"._{src.name}")  # macOS metadata
            if apple_double.is_file():
                try:
                    apple_double.unlink()
                except OSError:
                    pass
        return True

    def next_subproject_name(self, base: str = "Novella") -> str:
        """Lowest unused "Novella N" — numbering starts over as novellas
        are dropped (and at 1 when none remain)."""
        taken = {sp.name.strip().lower() for sp in self.subprojects}
        n = 1
        while f"{base} {n}".lower() in taken:
            n += 1
        return f"{base} {n}"

    @property
    def cleanup_leftovers(self) -> List[str]:
        """Folders the last move/drop finished without being able to delete."""
        return list(self._cleanup_leftovers)

    def move_main_content_to_subproject(self, subproject_id: str, *,
                                        project_file: Optional[str] = None) -> int:
        """Move every main-manuscript chapter (and main's drafts) into a
        subproject, after any chapters it already has. Returns the number
        of chapters moved.

        Transactional on disk:
          1. save the current state (so disk matches memory),
          2. copy each chapter folder into the subproject and verify every
             file's checksum — the model is untouched so far,
          3. re-point chapters / drafts at the subproject,
          4. back up the project file and save atomically,
          5. only then delete the old chapter folders.
        Any failure before the save removes the copies and restores the
        model, so the project is left exactly as it was.
        """
        import shutil
        sp = self.get_subproject(subproject_id)
        if sp is None:
            raise KeyError(f"No subproject with id {subproject_id!r}")
        main = self.get_main_manuscript()
        chapters = list(main.chapters)
        self._cleanup_leftovers = []
        if not chapters:
            return 0
        existing = list(sp.manuscript.chapters)
        offset = len(existing)
        project_dir = Path(project_file).parent if project_file else None

        if project_file:
            self.save_project(project_file)
            for ch in chapters:  # make sure prose is in memory, not just on disk
                if not ch.content and (ch.folder_path or ch.file_path):
                    ch.load_content_from_file(project_dir)

        root = sp.chapters_root
        plan = []  # (chapter, old_folder, new_folder, new_number)
        for i, ch in enumerate(chapters, 1):
            num = offset + i
            plan.append((ch, ch.folder_path, f"{root}/chapter_{num:03d}", num))
        taken = {c.folder_path for c in existing if c.folder_path}
        clash = [new for _c, _o, new, _n in plan if new in taken]
        if clash:
            raise RuntimeError(f"Target folder already used: {clash[0]}")

        # ── 2. copy + verify (no model changes yet) ──
        copied: List[Path] = []
        sources: List[Path] = []

        def _digest(path: Path) -> str:
            import hashlib
            return hashlib.sha1(path.read_bytes()).hexdigest()

        def _remove_copies():
            for d in copied:
                _remove_tree(d)
            if project_dir:
                root_dir = project_dir / sp.chapters_root
                try:
                    if root_dir.is_dir() and not any(root_dir.iterdir()):
                        root_dir.rmdir()
                except OSError:
                    pass

        if project_dir:
            try:
                for _ch, old, new, _num in plan:
                    dest = project_dir / new
                    if dest.exists():
                        raise RuntimeError(f"Target folder already exists: {new}")
                    if not old or not (project_dir / old).is_dir():
                        continue
                    src = project_dir / old
                    copied.append(dest)
                    shutil.copytree(src, dest, ignore=shutil.ignore_patterns(
                        *_METADATA_PATTERNS))
                    for f in src.rglob("*"):
                        if f.is_file() and not _is_metadata_file(f):
                            g = dest / f.relative_to(src)
                            if not g.is_file() or _digest(f) != _digest(g):
                                raise RuntimeError(f"Copy verification failed for {f}")
                    sources.append(src)
            except Exception:
                _remove_copies()
                raise

        # ── 3. re-point the model (snapshot first for rollback) ──
        snapshot = [(ch, ch.number, ch.folder_path, ch.file_path, ch.plan_file_path,
                     ch.folder_root, [(r, r.file_path) for r in ch.revisions])
                    for ch in chapters]
        moved_drafts = [d for d in self.drafts if d.subproject_id is None]

        def _rollback():
            for ch, num, fp, flp, pfp, fr, revs in snapshot:
                ch.number = num
                ch.folder_path, ch.file_path, ch.plan_file_path, ch.folder_root = fp, flp, pfp, fr
                for r, rfp in revs:
                    r.file_path = rfp
            main.chapters = chapters
            sp.manuscript.chapters = existing
            for d in moved_drafts:
                d.subproject_id = None

        for ch, old, new, num in plan:
            ch.number = num
            ch.folder_root = root
            if old:
                ch.folder_path = new
                for r in ch.revisions:
                    if r.file_path and r.file_path.startswith(old + "/"):
                        r.file_path = new + r.file_path[len(old):]
                if ch.file_path and ch.file_path.startswith(old + "/"):
                    ch.file_path = new + ch.file_path[len(old):]
            else:
                # Never saved as a folder: content is in memory and will be
                # written under the subproject root on the next save.
                ch.folder_path = None
                ch.file_path = None
                for r in ch.revisions:
                    r.file_path = ""
            ch.plan_file_path = None
        sp.manuscript.chapters = existing + chapters
        sp.manuscript.total_word_count = sum(c.word_count for c in sp.manuscript.chapters)
        main.chapters = []
        main.total_word_count = 0
        for d in moved_drafts:
            d.subproject_id = sp.id
        sp.updated_at = datetime.now()
        self._normalize_manuscript_roots()

        # ── 4. save (rollback on failure) ──
        if project_file:
            try:
                src = Path(project_file)
                if src.exists():
                    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                    shutil.copy2(str(src), str(src.with_name(f"{src.name}.pre-move-{ts}")))
                self.save_project(project_file)
            except Exception:
                _rollback()
                _remove_copies()
                raise
            # ── 5. old folders are now unreferenced ──
            for src_dir in sources:
                if not _remove_tree(src_dir):
                    self._cleanup_leftovers.append(str(src_dir))
        return len(chapters)

    def drafts_for_scope(self, subproject_id: Optional[str]) -> List['ManuscriptDraft']:
        return [d for d in self.drafts if d.subproject_id == subproject_id]

    def drafts_for_active(self) -> List['ManuscriptDraft']:
        return self.drafts_for_scope(self.active_subproject_id)

    def model_dump(self, **kwargs):
        """Dump in canonical form: ``manuscript`` is always the main one."""
        data = super().model_dump(**kwargs)
        main = self.get_main_manuscript()
        if main is not self.manuscript and isinstance(data, dict) and 'manuscript' in data:
            passthrough = {k: v for k, v in kwargs.items()
                           if k in ('mode', 'by_alias', 'exclude_unset', 'exclude_defaults',
                                    'exclude_none', 'round_trip', 'warnings')}
            data['manuscript'] = main.model_dump(**passthrough)
        from src.models import subproject_plots   # J.5: the first subproject's plot
        subproject_plots.canonical(self, data, {k: v for k, v in kwargs.items() if k in (
            'mode', 'by_alias', 'exclude_unset', 'exclude_defaults', 'exclude_none',
            'round_trip', 'warnings')})
        from src.models import subproject_studios   # B.1: every card of every Studio
        subproject_studios.merge_into(self, data, kwargs)
        return data

    def model_dump_json(self, *, indent: Optional[int] = None, **kwargs) -> str:
        kwargs['mode'] = 'json'
        return json.dumps(self.model_dump(**kwargs), indent=indent, default=str)

    def _check_folder_conflicts(self) -> None:
        """Refuse to save if chapters in different manuscripts share a folder.

        Saving would make one chapter's prose overwrite the other's.
        """
        owners: Dict[str, Optional[str]] = {}
        for scope, ms in self.iter_manuscripts():
            for ch in ms.chapters:
                if not ch.folder_path:
                    continue
                if ch.folder_path in owners and owners[ch.folder_path] != scope:
                    raise RuntimeError(
                        f"Refusing to save: chapter '{ch.title}' shares folder "
                        f"'{ch.folder_path}' with a chapter in another manuscript.")
                owners[ch.folder_path] = scope

    def create_draft_from_current(self, name: str, description: str = "",
                                  source: Optional[object] = None,
                                  parent_draft_id: Optional[str] = None) -> ManuscriptDraft:
        """Create a new draft snapshotting a given source.

        Args:
            name: Draft label.
            description: Optional description.
            source: A Manuscript OR ManuscriptDraft to clone from. If None,
                defaults to ``self.manuscript`` (the main manuscript).
            parent_draft_id: If the source is a draft, record its id so
                lineage is traceable.

        Chapter content is deep-copied. Disk file references (folder_path,
        file_path, revision file_paths) are stripped so the draft stays
        self-contained inside the project JSON.
        """
        import uuid as _uuid
        from copy import deepcopy

        # Default to main manuscript if no source given
        if source is None:
            source = self.manuscript
        if not hasattr(source, 'chapters'):
            source = self.manuscript

        # If the source is the main manuscript, pre-load chapter content
        # from disk so empty-content chapters (lazy-loaded) snapshot
        # with their real content.
        if any(source is ms for _, ms in self.iter_manuscripts()):
            project_dir = Path(self.project_path).parent if self.project_path else None
            if project_dir:
                for ch in source.chapters:
                    if not ch.content and (ch.folder_path or ch.file_path):
                        try:
                            ch.load_content_from_file(project_dir)
                        except Exception:
                            pass
                    try:
                        ch.mark_root_revision()
                    except Exception:
                        pass

        cloned_chapters = [deepcopy(ch) for ch in source.chapters]
        for ch in cloned_chapters:
            ch.id = str(_uuid.uuid4())[:8]
            ch.folder_path = ""
            ch.file_path = None
            for rev in ch.revisions:
                rev.file_path = ""
                if not rev.content and ch.content:
                    rev.content = ch.content

        # If snapshotting from a draft, record that draft as the parent
        if parent_draft_id is None and isinstance(source, ManuscriptDraft):
            parent_draft_id = source.id

        # The draft belongs to the same manuscript scope as its source.
        if isinstance(source, ManuscriptDraft):
            scope = source.subproject_id
        else:
            scope = next((s for s, ms in self.iter_manuscripts() if ms is source),
                         self.active_subproject_id)

        draft = ManuscriptDraft(
            id=str(_uuid.uuid4())[:8],
            name=name,
            description=description,
            chapters=cloned_chapters,
            parent_draft_id=parent_draft_id,
            subproject_id=scope,
        )
        self.drafts.append(draft)
        return draft

    def get_draft(self, draft_id: str) -> Optional[ManuscriptDraft]:
        """Look up a draft by id."""
        return next((d for d in self.drafts if d.id == draft_id), None)

    def delete_draft(self, draft_id: str,
                     preserve_chapter_revisions: bool = False) -> bool:
        """Remove a draft by id. Returns True if removed.

        Args:
            draft_id: Which draft to drop.
            preserve_chapter_revisions: If True, the draft's chapter-level
                revision history is merged into the main manuscript before
                the draft is deleted. For each draft chapter, we look up
                the main chapter with the same number (or, failing that,
                the same title) and append the draft's ChapterRevisions
                as new promoted revisions on the main chapter — with fresh
                revision_numbers and a parent pointer so lineage is clear.
                This guarantees no revision data is lost when a draft is
                dropped.
        """
        draft = self.get_draft(draft_id)
        if draft is None:
            return False

        if preserve_chapter_revisions:
            from copy import deepcopy
            from datetime import datetime as _dt
            # Merge into the manuscript the draft was made from, never
            # into whichever subproject happens to be active.
            owner = (self.get_manuscript_for(draft.subproject_id)
                     or self.get_main_manuscript())
            for draft_ch in draft.chapters:
                # Match by chapter number first, fall back to title
                target = next(
                    (c for c in owner.chapters
                     if c.number == draft_ch.number),
                    None)
                if target is None:
                    target = next(
                        (c for c in owner.chapters
                         if c.title == draft_ch.title),
                        None)
                if target is None:
                    continue

                # Snapshot the draft's current content as a revision
                # (even if it isn't in draft_ch.revisions yet)
                combined = list(draft_ch.revisions)
                has_current = any(r.content == draft_ch.content
                                  for r in combined) if draft_ch.content else True
                if draft_ch.content and not has_current:
                    combined.append(ChapterRevision(
                        revision_number=0,  # re-numbered below
                        content=draft_ch.content,
                        html_content=getattr(draft_ch, 'html_content', ''),
                        notes=f"Current content of draft '{draft.name}' "
                              f"at time of deletion",
                        word_count=getattr(draft_ch, 'word_count', 0),
                    ))

                # Merge each preserved revision into target with a new number
                for src_rev in combined:
                    new_num = target._next_revision_number()
                    new_rev = deepcopy(src_rev)
                    new_rev.revision_number = new_num
                    new_rev.file_path = ""  # will be re-derived on next save
                    new_rev.is_original = False
                    # Record provenance in notes
                    provenance = (f"[merged from draft '{draft.name}' "
                                  f"(rev {src_rev.revision_number})]")
                    new_rev.notes = (
                        f"{new_rev.notes}\n{provenance}".strip()
                        if new_rev.notes else provenance)
                    # Keep the label, prefix if blank
                    if not new_rev.label:
                        new_rev.label = f"from '{draft.name}'"
                    target.revisions.append(new_rev)
                target.updated_at = _dt.now()

        before = len(self.drafts)
        self.drafts = [d for d in self.drafts if d.id != draft_id]
        return len(self.drafts) < before

    def save_project(self, file_path: str, save_chapters_separately: bool = True):
        """Save project to JSON file.

        Args:
            file_path: Path to save the project.json file
            save_chapters_separately: If True, save chapters as separate files
        """
        self.updated_at = datetime.now()
        project_dir = Path(file_path).parent

        # First save over an older-format file: keep the original first.
        self._backup_before_upgrade(file_path)
        self.schema_version = max(self.schema_version or 0, CURRENT_SCHEMA_VERSION)

        # Make sure every chapter (main and subprojects) points at its own
        # manuscript's folder root before anything touches disk.
        self._sync_active_manuscript()
        self._normalize_manuscript_roots()

        # Save chapters to separate files if enabled
        if save_chapters_separately:
            self._check_folder_conflicts()
            # Save all chapter content/revisions to disk, for the main
            # manuscript AND every subproject (all are kept in memory).
            # Every chapter with a folder or revisions gets saved — the
            # protection against accidental blanking happens in save_to_model,
            # not here. By the time we reach disk write, content is authoritative.
            for _scope, ms in self.iter_manuscripts():
                for chapter in ms.chapters:
                    # Skip only brand-new chapters that have never been initialized
                    if not chapter.folder_path and not chapter.revisions and not chapter.content:
                        continue
                    chapter.save_content_to_file(project_dir)

            # Build JSON without content fields to save space.
            # Instead of mutating in-memory state (dangerous if interrupted),
            # serialize to dict first, then strip content from the dict.
            # model_dump is canonical: 'manuscript' is always the main one.
            project_dict = self.model_dump(mode='json')
            ms_dicts = [project_dict.get('manuscript', {})] + [
                sp.get('manuscript', {}) for sp in project_dict.get('subprojects', [])]
            for ms_dict in ms_dicts:
                for ch_dict in ms_dict.get('chapters', []):
                    ch_dict['content'] = ""
                    ch_dict['html_content'] = ""
                    for rev_dict in ch_dict.get('revisions', []):
                        rev_dict['content'] = ""
                        rev_dict['html_content'] = ""

            # Write to temp file first, then atomically replace
            import tempfile
            tmp_fd, tmp_path = tempfile.mkstemp(
                dir=str(project_dir), suffix='.json.tmp'
            )
            try:
                with os.fdopen(tmp_fd, 'w', encoding='utf-8') as f:
                    json.dump(project_dict, f, indent=2, default=str)
                # Atomic rename (same filesystem)
                os.replace(tmp_path, file_path)
            except Exception:
                # Clean up temp file on failure; in-memory state is untouched
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
                raise
            self._write_subproject_sidecars(project_dir, project_dict)
        else:
            # Legacy: save everything in one file
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.model_dump(mode='json'), f, indent=2, default=str)
        from src.data import plot_store; plots = plot_store.save(self, file_path)   # J.5: own plots
        from src.data import studio_store; studios = studio_store.save(self, file_path)   # B.1: own Studios
        self._side_not_written = [what for what, ok in (
            ("the subprojects' own plots", plots), ("the subprojects' own Studios", studios)) if not ok]
        from src.data import change_store; change_store.carry(self, file_path)   # PC.5: the points of change go along (Save As, a first save)
        from src.data import picture_changes; picture_changes.carry(self, file_path)   # PC.10: the pictures brought in go along (Save As)
        from src.data import interviews; interviews.carry(self, file_path)   # Z.9: the interviews go along (Save As, a first save)
        from src.data import sources_store; sources_store.carry(self, file_path)   # Z.9: and the sources list, which Save As left behind

        self.project_path = file_path

    def _backup_before_upgrade(self, file_path: str) -> None:
        """Copy an older-format project file aside before rewriting it.

        Runs once per loaded project, only when the file on disk predates
        CURRENT_SCHEMA_VERSION. Existing backups are never overwritten.
        """
        if (self._upgrade_backup_done or self._loaded_schema_version is None
                or self._loaded_schema_version >= CURRENT_SCHEMA_VERSION):
            return
        src = Path(file_path)
        if src.exists():
            import shutil
            dest = src.with_name(
                f"{src.name}.v{self._loaded_schema_version}-backup")
            if dest.exists():
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                dest = src.with_name(
                    f"{src.name}.v{self._loaded_schema_version}-backup-{ts}")
            shutil.copy2(str(src), str(dest))
            print(f"  Backed up pre-upgrade project file to {dest.name}")
        self._upgrade_backup_done = True

    def _write_subproject_sidecars(self, project_dir: Path,
                                   project_dict: Dict) -> None:
        """Write subprojects/<id>/subproject.json for each subproject.

        Uses the already content-stripped dict from save_project. Failures
        are non-fatal — the project file itself is already saved.
        """
        import tempfile
        drafts_by_scope: Dict[str, List[str]] = {}
        for d in self.drafts:
            if d.subproject_id:
                drafts_by_scope.setdefault(d.subproject_id, []).append(d.id)
        for sp_dict in project_dict.get('subprojects', []):
            sp_id = sp_dict.get('id', '')
            if not _SAFE_SUBPROJECT_ID.match(sp_id or ''):
                continue
            folder = Path(project_dir) / SUBPROJECTS_DIR / sp_id
            try:
                folder.mkdir(parents=True, exist_ok=True)
                payload = {"schema_version": CURRENT_SCHEMA_VERSION,
                           "project_name": self.name,
                           "subproject": sp_dict,
                           "draft_ids": drafts_by_scope.get(sp_id, [])}
                from src.data import plot_store   # J.5: the plot's recovery copy
                payload.update(plot_store.sidecar_part(self, sp_id, folder / SUBPROJECT_SIDECAR))
                from src.data import studio_store   # B.1: the Studio's recovery copy
                payload.update(studio_store.sidecar_part(self, sp_id, folder / SUBPROJECT_SIDECAR))
                fd, tmp = tempfile.mkstemp(dir=str(folder), suffix='.json.tmp')
                with os.fdopen(fd, 'w', encoding='utf-8') as f:
                    json.dump(payload, f, indent=2, default=str)
                os.replace(tmp, folder / SUBPROJECT_SIDECAR)
            except Exception as e:
                print(f"  Warning: could not write sidecar for subproject "
                      f"{sp_id}: {e}")

    def _recover_orphan_subprojects(self, project_dir: Path) -> List[str]:
        """Re-attach subprojects whose folder exists but the file lost them.

        Happens when an app version without subproject support re-saves
        the project. Archived subprojects (subprojects/_deleted) are never
        resurrected. Returns the names of recovered subprojects.
        """
        root = Path(project_dir) / SUBPROJECTS_DIR
        if not root.is_dir():
            return []
        known = {sp.id for sp in self.subprojects}
        recovered: List[str] = []
        for sidecar in sorted(root.glob(f"*/{SUBPROJECT_SIDECAR}")):
            sp_id = sidecar.parent.name
            if sp_id in known or not _SAFE_SUBPROJECT_ID.match(sp_id):
                continue
            try:
                payload = json.loads(sidecar.read_text(encoding='utf-8'))
                sp_data = dict(payload.get("subproject") or {})
                sp_data["id"] = sp_id  # the folder is the source of truth
                sp_data = self._repair_subprojects([sp_data])[0]
                sp = Subproject(**sp_data)
            except Exception as e:
                print(f"  Warning: could not recover subproject from "
                      f"{sidecar}: {e}")
                continue
            self.subprojects.append(sp)
            known.add(sp_id)
            from src.data import plot_store; plot_store.recover_one(self, sp_id, payload)   # J.5
            from src.data import studio_store; studio_store.recover_one(self, sp_id, payload)   # B.1
            # Drafts survive an older-app save but lose their scope.
            for d in self.drafts:
                if d.id in set(payload.get("draft_ids") or []) and d.subproject_id is None:
                    d.subproject_id = sp_id
            recovered.append(sp.name)
        if recovered:
            self._normalize_manuscript_roots()
        return recovered

    @classmethod
    def load_project(cls, file_path: str) -> 'WriterProject':
        """Load project from JSON file with backwards compatibility and repair."""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("Project file is not a JSON object")

        raw_version = data.get('schema_version', 1)
        if not isinstance(raw_version, int) or raw_version < 1:
            raw_version = 1
        if raw_version > CURRENT_SCHEMA_VERSION:
            print(f"  Note: project was saved by a newer version (format "
                  f"{raw_version}); unknown fields will be preserved.")

        # Repair and migrate data before loading
        data = cls._repair_project_data(data, file_path)

        try:
            project = cls(**data)
        except Exception as e:
            # If standard loading fails, try field-by-field recovery
            project = cls._recover_project_fields(data, file_path, e)

        project.project_path = file_path
        # Set before any repair save below, so the original file is
        # backed up before it is first rewritten.
        project._loaded_schema_version = raw_version

        project_dir = Path(file_path).parent
        needs_save = False
        recovered = project._recover_orphan_subprojects(project_dir)
        if recovered:
            print(f"  Recovered subproject(s) missing from the project file: "
                  f"{', '.join(recovered)}")
            needs_save = True
        from src.data import plot_store; plot_store.load_into(project)   # J.5: own plots
        from src.data import studio_store; studio_store.load_into(project)   # B.1: own Studios

        # Load chapter content and migrate to folder-based format if needed,
        # for the main manuscript and every subproject.
        for _scope, ms in project.iter_manuscripts():
            if cls._load_manuscript_chapters(ms, project_dir):
                needs_save = True

        # If we migrated or repaired, save the updated project metadata
        if needs_save:
            try:
                print("  Saving repaired project metadata...")
                project.save_project(file_path)
                print("  Repair complete.")
            except Exception as e:
                print(f"  Warning: Could not save repair: {e}")

        return project

    @staticmethod
    def _load_manuscript_chapters(manuscript: 'Manuscript', project_dir: Path) -> bool:
        """Load one manuscript's chapter files, migrating/repairing as needed.

        Returns True if anything was migrated or repaired (caller re-saves).
        """
        needs_save = False
        for chapter in manuscript.chapters:
            # Check if migration to folder-based format is needed
            if not chapter.folder_path and chapter.file_path:
                print(f"  Migrating chapter {chapter.number} '{chapter.title}' to folder format...")
                # Load content first from legacy flat file
                chapter.load_content_from_file(project_dir)
                # Then migrate to folder structure
                chapter.migrate_to_folder(project_dir)
                # Pull legacy plan into planning.outline for the
                # AI-Assistant outline panel.
                chapter.load_plan_from_file(project_dir)
                needs_save = True
            elif chapter.folder_path:
                # Already folder-based, just load content
                chapter.load_content_from_file(project_dir)
                chapter.load_plan_from_file(project_dir)
            elif chapter.file_path:
                # Fallback: legacy flat file
                chapter.load_content_from_file(project_dir)
                # Even without a folder, a stale legacy chapter.plan
                # value may already be on the model. Mirror it into
                # planning.outline so the panel surfaces it.
                if (chapter.plan and chapter.plan.strip()
                        and not (chapter.planning.outline or "")
                        .strip()):
                    chapter.planning.outline = chapter.plan

        # Verify chapter numbering and folder_path consistency.
        # After a crash during a move operation, chapter.number or folder_path
        # in the JSON may not match the actual folder layout on disk.
        for i, chapter in enumerate(manuscript.chapters, 1):
            if chapter.number != i:
                print(f"  Fixing chapter numbering: '{chapter.title}' was {chapter.number}, now {i}")
                chapter.number = i
                needs_save = True

            expected_folder = chapter._folder_name()
            if chapter.folder_path and chapter.folder_path != expected_folder:
                # folder_path doesn't match number — check which folder actually
                # exists on disk and reconcile
                old_dir = project_dir / chapter.folder_path
                new_dir = project_dir / expected_folder
                if old_dir.exists() and not new_dir.exists():
                    # The folder is at the old path; move it
                    import shutil
                    print(f"  Reconciling chapter folder: {chapter.folder_path} → {expected_folder}")
                    new_dir.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(old_dir), str(new_dir))
                # Update path references
                old_folder = chapter.folder_path
                chapter.folder_path = expected_folder
                for rev in chapter.revisions:
                    if rev.file_path and old_folder in rev.file_path:
                        rev.file_path = rev.file_path.replace(old_folder, expected_folder)
                if chapter.file_path and old_folder in chapter.file_path:
                    chapter.file_path = chapter.file_path.replace(old_folder, expected_folder)
                needs_save = True
        return needs_save

    @classmethod
    def _repair_project_data(cls, data: dict, file_path: str) -> dict:
        """Repair and migrate project data for backwards compatibility.

        This handles:
        - Missing required fields
        - Old field formats that need migration
        - Corrupted nested data
        """
        # Ensure required top-level fields exist
        if 'name' not in data or not data['name']:
            # Try to get name from file path
            data['name'] = Path(file_path).stem.replace('.writerproj', '') or 'Recovered Project'

        # Ensure all main sections exist with defaults
        section_defaults = {
            'worldbuilding': {},
            'characters': [],
            'story_planning': {},
            'manuscript': {},
            'generated_images': [],
            'agent_contacts': [],
            'dictionary': {},
            'prose_profile': {},
        }

        for section, default in section_defaults.items():
            if section not in data:
                data[section] = default

        # Repair worldbuilding section
        data['worldbuilding'] = cls._repair_worldbuilding(data.get('worldbuilding', {}))

        # Repair characters list
        data['characters'] = cls._repair_characters(data.get('characters', []))

        # Repair story planning
        data['story_planning'] = cls._repair_story_planning(data.get('story_planning', {}))

        # Repair manuscript
        data['manuscript'] = cls._repair_manuscript(data.get('manuscript', {}))

        # Repair generated images
        data['generated_images'] = cls._repair_generated_images(data.get('generated_images', []))

        # Repair agent contacts
        data['agent_contacts'] = cls._repair_agent_contacts(data.get('agent_contacts', []))

        # Format version: 1 when absent (pre-subproject files).
        if not isinstance(data.get('schema_version'), int):
            data['schema_version'] = 1

        # Repair subprojects (absent in projects created before novellas)
        data['subprojects'] = cls._repair_subprojects(data.get('subprojects', []))
        active = data.get('active_subproject_id')
        if not isinstance(active, str) or active not in {sp['id'] for sp in data['subprojects']}:
            data['active_subproject_id'] = None

        return data

    @classmethod
    def _repair_subprojects(cls, sp_data: list) -> list:
        """Repair subprojects list: path-safe unique ids, names, manuscripts."""
        if not isinstance(sp_data, list):
            return []
        import uuid as _uuid
        repaired = []
        seen = set()
        for i, sp in enumerate(sp_data):
            if not isinstance(sp, dict):
                continue
            sp_id = sp.get('id')
            if not isinstance(sp_id, str) or not _SAFE_SUBPROJECT_ID.match(sp_id) or sp_id in seen:
                sp_id = _uuid.uuid4().hex[:8]
                while sp_id in seen:
                    sp_id = _uuid.uuid4().hex[:8]
                sp['id'] = sp_id
            seen.add(sp_id)
            if not isinstance(sp.get('name'), str) or not sp['name'].strip():
                sp['name'] = f"Novella {i + 1}"
            if not isinstance(sp.get('description'), str):
                sp['description'] = ''
            if not isinstance(sp.get('kind'), str):
                sp['kind'] = 'novella'
            sp['manuscript'] = cls._repair_manuscript(sp.get('manuscript', {}))
            repaired.append(sp)
        return repaired

    @classmethod
    def _repair_worldbuilding(cls, wb_data: dict) -> dict:
        """Repair worldbuilding data."""
        if not isinstance(wb_data, dict):
            return {}

        # Ensure all text fields are strings
        text_fields = ['mythology', 'planets', 'climate', 'history', 'politics',
                       'military', 'economy', 'power_hierarchy']
        for field in text_fields:
            if field not in wb_data or not isinstance(wb_data.get(field), str):
                wb_data[field] = wb_data.get(field, '') if isinstance(wb_data.get(field), str) else ''

        # Ensure element dicts exist
        element_fields = ['mythology_elements', 'planets_elements', 'climate_elements',
                          'history_elements', 'politics_elements', 'military_elements',
                          'economy_elements', 'power_hierarchy_elements', 'custom_sections']
        for field in element_fields:
            if field not in wb_data or not isinstance(wb_data.get(field), dict):
                wb_data[field] = {}

        # Ensure list fields exist
        list_fields = ['factions', 'myths', 'places', 'climate_presets', 'technologies',
                       'flora', 'fauna', 'stars', 'star_systems', 'cultures']
        for field in list_fields:
            if field not in wb_data or not isinstance(wb_data.get(field), list):
                wb_data[field] = []

        return wb_data

    @classmethod
    def _repair_characters(cls, chars_data: list) -> list:
        """Repair characters list."""
        if not isinstance(chars_data, list):
            return []

        repaired = []
        for i, char in enumerate(chars_data):
            if not isinstance(char, dict):
                continue

            # Ensure required fields
            if 'id' not in char or not char['id']:
                char['id'] = f"char_{i}_{datetime.now().timestamp()}"
            if 'name' not in char or not char['name']:
                char['name'] = f"Unknown Character {i+1}"
            if 'character_type' not in char:
                char['character_type'] = 'minor'

            # Ensure optional fields have correct types
            if not isinstance(char.get('social_network'), dict):
                char['social_network'] = {}

            # Backwards compatibility: add structured personality fields
            for field_name, default in [
                ('personality_traits', []), ('motivations', ''), ('fears', ''),
                ('speaking_style', ''), ('emotional_baseline', ''),
                ('personality_arc', []),
            ]:
                if field_name not in char:
                    char[field_name] = default

            repaired.append(char)

        return repaired

    @classmethod
    def _repair_story_planning(cls, sp_data: dict) -> dict:
        """Repair story planning data."""
        if not isinstance(sp_data, dict):
            return {}

        # Ensure freytag_pyramid exists
        if 'freytag_pyramid' not in sp_data or not isinstance(sp_data.get('freytag_pyramid'), dict):
            sp_data['freytag_pyramid'] = {}

        # Repair freytag pyramid fields
        fp = sp_data['freytag_pyramid']
        for field in ['exposition', 'rising_action', 'climax', 'falling_action', 'resolution']:
            if not isinstance(fp.get(field), str):
                fp[field] = ''
        if not isinstance(fp.get('events'), list):
            fp['events'] = []

        # Ensure other fields
        if not isinstance(sp_data.get('main_plot'), str):
            sp_data['main_plot'] = ''
        if not isinstance(sp_data.get('subplots'), list):
            sp_data['subplots'] = []
        if not isinstance(sp_data.get('themes'), list):
            sp_data['themes'] = []

        return sp_data

    @classmethod
    def _repair_manuscript(cls, ms_data: dict) -> dict:
        """Repair manuscript data."""
        if not isinstance(ms_data, dict):
            return {}

        # Ensure required fields
        if not isinstance(ms_data.get('title'), str):
            ms_data['title'] = 'Untitled Manuscript'
        if not isinstance(ms_data.get('author'), str):
            ms_data['author'] = ''
        if not isinstance(ms_data.get('chapters'), list):
            ms_data['chapters'] = []

        # Repair each chapter
        repaired_chapters = []
        for i, chapter in enumerate(ms_data.get('chapters', [])):
            if not isinstance(chapter, dict):
                continue

            # Ensure required chapter fields
            if 'id' not in chapter or not chapter['id']:
                chapter['id'] = f"chapter_{i}_{datetime.now().timestamp()}"
            if 'number' not in chapter:
                chapter['number'] = i + 1
            if 'title' not in chapter or not chapter['title']:
                chapter['title'] = f"Chapter {chapter['number']}"
            if not isinstance(chapter.get('content'), str):
                chapter['content'] = ''
            if not isinstance(chapter.get('revisions'), list):
                chapter['revisions'] = []
            if not isinstance(chapter.get('annotations'), list):
                chapter['annotations'] = []

            repaired_chapters.append(chapter)

        ms_data['chapters'] = repaired_chapters
        return ms_data

    @classmethod
    def _repair_generated_images(cls, images_data: list) -> list:
        """Repair generated images list."""
        if not isinstance(images_data, list):
            return []

        repaired = []
        for i, img in enumerate(images_data):
            if not isinstance(img, dict):
                continue

            # Ensure required fields
            if 'id' not in img or not img['id']:
                img['id'] = f"img_{i}_{datetime.now().timestamp()}"
            if 'image_path' not in img:
                continue  # Skip images without paths
            if 'prompt' not in img:
                img['prompt'] = ''
            if 'image_type' not in img:
                img['image_type'] = 'scene'

            repaired.append(img)

        return repaired

    @classmethod
    def _repair_agent_contacts(cls, agents_data: list) -> list:
        """Repair agent contacts list."""
        if not isinstance(agents_data, list):
            return []

        repaired = []
        for i, agent in enumerate(agents_data):
            if not isinstance(agent, dict):
                continue

            # Ensure required fields
            if 'id' not in agent or not agent['id']:
                agent['id'] = f"agent_{i}_{datetime.now().timestamp()}"
            if 'name' not in agent or not agent['name']:
                agent['name'] = f"Unknown Agent {i+1}"

            # Ensure optional fields
            for field in ['agency', 'email', 'phone', 'notes']:
                if not isinstance(agent.get(field), str):
                    agent[field] = ''
            if not isinstance(agent.get('submissions'), list):
                agent['submissions'] = []

            repaired.append(agent)

        return repaired

    @classmethod
    def _recover_project_fields(cls, data: dict, file_path: str, original_error: Exception) -> 'WriterProject':
        """Last-resort recovery: create project with whatever data we can salvage."""
        print(f"Warning: Project file had errors, attempting recovery. Original error: {original_error}")

        # Create minimal project
        project = cls(
            name=data.get('name', Path(file_path).stem or 'Recovered Project'),
            description=data.get('description', f'Recovered from corrupted file. Original error: {original_error}')
        )

        # Try to recover each section independently
        try:
            project.worldbuilding = WorldBuilding(**cls._repair_worldbuilding(data.get('worldbuilding', {})))
        except Exception as e:
            print(f"Could not recover worldbuilding: {e}")

        try:
            chars = cls._repair_characters(data.get('characters', []))
            project.characters = [Character(**c) for c in chars]
        except Exception as e:
            print(f"Could not recover characters: {e}")

        try:
            project.story_planning = StoryPlanning(**cls._repair_story_planning(data.get('story_planning', {})))
        except Exception as e:
            print(f"Could not recover story planning: {e}")

        try:
            project.manuscript = Manuscript(**cls._repair_manuscript(data.get('manuscript', {})))
        except Exception as e:
            print(f"Could not recover manuscript: {e}")

        try:
            imgs = cls._repair_generated_images(data.get('generated_images', []))
            project.generated_images = [GeneratedImage(**img) for img in imgs]
        except Exception as e:
            print(f"Could not recover generated images: {e}")

        try:
            agents = cls._repair_agent_contacts(data.get('agent_contacts', []))
            project.agent_contacts = [AgentContact(**a) for a in agents]
        except Exception as e:
            print(f"Could not recover agent contacts: {e}")

        # Recover each subproject independently so one bad novella
        # doesn't take the others down with it.
        for sp in cls._repair_subprojects(data.get('subprojects', [])):
            try:
                project.subprojects.append(Subproject(**sp))
            except Exception as e:
                print(f"Could not recover subproject '{sp.get('name')}': {e}")
        project._sync_active_manuscript()
        project._normalize_manuscript_roots()
        active = data.get('active_subproject_id')
        if active and project.get_subproject(active) is not None:
            project.activate_subproject(active)

        return project


# Every nested part of the project file keeps fields it does not recognise,
# as the top level already does, so a newer version's data survives a save
# by this one (piece 0.4).
from src.models.keep_unknown_fields import keep_unknown_fields  # noqa: E402

keep_unknown_fields(WriterProject)
