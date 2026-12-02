"""A small window stand-in for the chat's actions (A.1): it borrows the
main window's own methods for applying and refreshing, and holds only the
screens a test gives it."""

from types import SimpleNamespace as NS

from src.models.project import Chapter, Character, Manuscript, WorldBuilding, WriterProject
from src.models.worldbuilding_objects import Faction, FactionType
from src.video_studio.models import Scene, VideoStudio


class FakeChat:
    def __init__(self, stand):
        self.stand = stand
        self.said = []
        self.links = []
        self.chat_history = NS(append=self.links.append)

    def add_message(self, role, text, **_kw):
        self.said.append(text)

    def set_characters(self, _chars):
        pass

    def window(self):
        return self.stand


def project(tmp_path=None):
    p = WriterProject(name="Harbour", manuscript=Manuscript(title="Harbour"))
    if tmp_path is not None:
        p.project_path = str(tmp_path / "h.writerproj")
    p.manuscript.chapters.append(Chapter(id="c1", number=1, title="Cold Case",
                                         folder_root=p.manuscript.folder_root))
    p.characters = [Character(id="m", name="Mara Venn", character_type="protagonist"),
                    Character(id="t", name="Tobin", character_type="minor")]
    wb = WorldBuilding()
    t = list(FactionType)[0]
    wb.factions = [Faction(id="f1", name="Harbour Guild", faction_type=t, leader="Mara"),
                   Faction(id="f2", name="Salt Court", faction_type=t)]
    p.worldbuilding = wb
    st = VideoStudio()
    for i, n in enumerate(("The pier", "The fire", "The tide")):
        s = Scene(name=n, chapter_id="c1")
        s.grid_col, s.grid_row = i, 0
        st.scenes.append(s)
    for a, b in zip(st.scenes, st.scenes[1:]):
        st.add_hop(a.id, b.id)
    p.video_studio = st
    return p


def stand(p, **widgets):
    from src.ui.main_window import MainWindow

    class Stand:
        _apply_chat_actions = MainWindow._apply_chat_actions
        _refresh_project_widgets = MainWindow._refresh_project_widgets
        _refresh_story_planning_after_create = MainWindow._refresh_story_planning_after_create
        _run_chat_intent = MainWindow._run_chat_intent

        def __init__(self):
            self.current_project = p
            self.changed = 0
            self.chat_widget = FakeChat(self)
            self.image_generator = NS(set_characters=lambda _c: None)
            self._rag_initialized = False
            self._rag_system = None
            self.characters_widget = NS(load_data=lambda _c: None)
            self.worldbuilding_widget = NS(load_data=lambda _w: None)
            self.chapter_id = "c1"

        def _current_chapter_id(self):
            return self.chapter_id

        def _on_content_changed(self):
            self.changed += 1

        def _record_chat_turn(self, *_a):
            pass

    s = Stand()
    s.__dict__.update(widgets)
    return s
