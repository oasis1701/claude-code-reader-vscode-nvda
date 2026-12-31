"""Small stand-ins for the parts of NVDA that panel.py uses.

They copy the order of calls in NVDA 2026.3.1 and nothing more. Real NVDA still has to be tried.
"""

import enum
import sys
import types


class Role(enum.Enum):
    DOCUMENT = 1
    EDITABLETEXT = 2
    BUTTON = 3


class Obj:
    """An NVDA object. NVDA makes new objects for the same control, so equality is by id."""

    def __init__(self, id, role, window=1, description=None):
        self.id, self.role, self.windowHandle, self.description = id, role, window, description
        self.name = {"prompt": "Message input"}.get(id, "")
        self.appModule = types.SimpleNamespace(waitingPanel=None)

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
        return types.SimpleNamespace(textInfo=textInfo, vbufFieldIdentifier=(1, 1))

    def _iterNodesByType(self, nodeType, direction="next", pos=None):
        return (self._item(n) for n in self.names[nodeType])

    def _iterNodesByAttribs(self, attribs, direction="next", pos=None, nodeType=None):
        return (self._item(n) for n in self.names["region"])


class Document:
    pass


focus = None
spoken = []
logged = []


def install():
    def module(name, **attribs):
        m = types.ModuleType(name)
        m.__dict__.update(attribs)
        sys.modules[name] = m

    log = types.SimpleNamespace(info=logged.append, exception=lambda *a, **k: None)
    module("api", getFocusObject=lambda: focus)
    module("controlTypes", Role=Role)
    module("logHandler", log=log)
    module("speech", speakText=spoken.append)
    module("winUser", GA_ROOT=2, getAncestor=lambda handle, flags: handle // 100)
    module("NVDAObjects")
    module("NVDAObjects.IAccessible")
    module("NVDAObjects.IAccessible.chromium", ChromeVBuf=ChromeVBuf, Document=Document)
    module("virtualBuffers", VBufStorage_findMatch_word=str)
