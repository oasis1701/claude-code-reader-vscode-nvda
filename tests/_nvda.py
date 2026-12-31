"""Small stand-ins for the parts of NVDA that panel.py uses.

They copy the order of calls in NVDA 2026.3.1 and nothing more. Real NVDA still has to be tried.
"""

import builtins
import enum
import sys
import types


class Role(enum.Enum):
    DOCUMENT = 1
    EDITABLETEXT = 2
    BUTTON = 3
    TOGGLEBUTTON = 4
    WINDOW = 5
    PANE = 6
    FRAME = 7
    APPLICATION = 8
    UNKNOWN = 9


class OutputReason(enum.Enum):
    CARET = 1


UNIT_LINE = "line"
UNIT_PARAGRAPH = "paragraph"


class TextInfo:
    """A range in a document whose text is a list of lines. Each line is also a paragraph.
    A line is a list of strings and of field commands, as in getTextWithFields.
    """

    def __init__(self, document, start, end):
        self.document, self.start, self.end = document, start, end

    @property
    def _startOffset(self):
        return self.start

    @property
    def _endOffset(self):
        return self.end

    def copy(self):
        return TextInfo(self.document, self.start, self.end)

    def collapse(self, end=False):
        self.start = self.end = self.end if end else self.start

    def expand(self, unit):
        assert unit in (UNIT_LINE, UNIT_PARAGRAPH)
        self.end = self.start + 1

    def compareEndPoints(self, other, which):
        mine, theirs = which.split("To")
        return getattr(self, mine) - getattr(other, theirs.lower())

    def setEndPoint(self, other, which):
        mine, theirs = which.split("To")
        setattr(self, mine, getattr(other, theirs.lower()))

    def getTextWithFields(self):
        return [field for line in self.document.lines[self.start : self.end] for field in line]

    @property
    def text(self):
        return "".join(f for f in self.getTextWithFields() if isinstance(f, str))

    def _getControlFieldAttribs(self, docHandle, id):
        if id not in self.document.labels or self.document.starts[id] != self.start:
            raise LookupError
        return {"name": self.document.labels[id]}

    def _getOffsetsFromFieldIdentifier(self, docHandle, id):
        if id not in self.document.starts:
            raise LookupError
        return self.document.starts[id], self.document.ends[id]


class Obj:
    """An NVDA object. NVDA makes new objects for the same control, so equality is by id."""

    def __init__(self, id, role, window=1, description=None):
        self.id, self.role, self.windowHandle, self.description = id, role, window, description
        self.name = {"prompt": "Message input"}.get(id, "")
        self.appModule = types.SimpleNamespace(waitingPanels=())

    def __eq__(self, other):
        return isinstance(other, Obj) and self.id == other.id

    def __hash__(self):
        return hash(self.id)


class ChromeVBuf:
    def __init__(self, root):
        self.rootNVDAObject = root
        self.passThrough = False
        self.isReady = True
        self._lastFocusObj = None
        self._enteringFromOutside = True
        self.handledByNVDA = []
        self.activated = None
        self.currentFocusableNVDAObject = root
        self.disableAutoPassThrough = False
        self.selection = None
        self.lines = []
        self.labels, self.starts, self.ends = {}, {}, {}
        self.articles = []
        self.buttons = []
        self.names = {"edit": ["Message input"], "region": []}

    def _postGainFocus(self, obj):
        pass

    def _activatePosition(self, obj=None, info=None):
        self.activated = obj.id if obj else "text at the cursor"

    def event_gainFocus(self, obj, nextHandler):
        self.handledByNVDA.append(obj.id)
        self._lastFocusObj = obj

    event_gainFocus.ignoreIsReady = True

    def _item(self, name):
        attribs = {"name": name}
        textInfo = types.SimpleNamespace(_getControlFieldAttribs=lambda docHandle, id: attribs)
        return types.SimpleNamespace(document=self, textInfo=textInfo, vbufFieldIdentifier=(1, 1))

    def _iterNodesByType(self, nodeType, direction="next", pos=None):
        if nodeType == "article":
            return iter([self._textItem(id, self.starts[id], self.ends[id]) for id in self.articles])
        if nodeType == "button":
            return (self._textItem(None, *span) for span in self.buttons)
        return (self._item(n) for n in self.names[nodeType])

    def _textItem(self, id, start, end):
        return types.SimpleNamespace(
            document=self, textInfo=TextInfo(self, start, end), vbufFieldIdentifier=(1, id)
        )

    def makeTextInfo(self, offsets):
        return TextInfo(self, offsets.startOffset, offsets.endOffset)

    def _iterNodesByAttribs(self, attribs, direction="next", pos=None, nodeType=None):
        return (self._item(n) for n in self.names["region"])


class Document:
    pass


class BuiltinAppModule:
    def __init__(self, *args, **kwargs):
        pass

    def chooseNVDAObjectOverlayClasses(self, obj, clsList):
        pass

    def terminate(self):
        pass


class VSCodeDocument(Document):
    pass


def script(description, category, gesture, speakOnDemand=False):
    def decorate(function):
        function.description, function.category, function.gesture = description, category, gesture
        return function

    return decorate


class Config(dict):
    spec = {}


class Decider:
    def __init__(self):
        self.handlers = []

    def register(self, handler):
        self.handlers.append(handler)

    def unregister(self, handler):
        self.handlers.remove(handler)


focus = None
foreground = types.SimpleNamespace(name="Chat - my project - Visual Studio Code")
gestures = Decider()
conf = Config(claudeCodeReader={"countEverything": False})
messages = []
lines = []
spoken = []
logged = []


def install():
    def module(name, **attribs):
        m = types.ModuleType(name)
        m.__dict__.update(attribs)
        sys.modules[name] = m

    log = types.SimpleNamespace(info=logged.append, exception=lambda *a, **k: None)
    module("api", getFocusObject=lambda: focus, getForegroundObject=lambda: foreground)
    module("controlTypes", Role=Role, OutputReason=OutputReason)
    module("textInfos", UNIT_LINE=UNIT_LINE, UNIT_PARAGRAPH=UNIT_PARAGRAPH)
    offsets = types.ModuleType("textInfos.offsets")
    offsets.Offsets = lambda start, end: types.SimpleNamespace(startOffset=start, endOffset=end)
    sys.modules["textInfos.offsets"] = sys.modules["textInfos"].offsets = offsets
    module("browseMode", reportPassThrough=lambda document: messages.append("mode reported"))
    module("ui", message=messages.append)
    module("config", conf=conf)
    module("scriptHandler", script=script)
    module("addonHandler", initTranslation=lambda: setattr(builtins, "_", lambda text: text))
    module("inputCore", decide_executeGesture=gestures)
    module("nvdaBuiltin")
    module("nvdaBuiltin.appModules")
    module("nvdaBuiltin.appModules.code", AppModule=BuiltinAppModule, VSCodeDocument=VSCodeDocument)
    module("logHandler", log=log)
    module("speech", speakText=spoken.append, speakTextInfo=lambda info, **k: lines.append(info.text))
    module("winUser", GA_ROOT=2, getAncestor=lambda handle, flags: handle // 100)
    module("NVDAObjects")
    module("NVDAObjects.IAccessible")
    module("NVDAObjects.IAccessible.chromium", ChromeVBuf=ChromeVBuf, Document=Document)
    module("virtualBuffers", VBufStorage_findMatch_word=str)
