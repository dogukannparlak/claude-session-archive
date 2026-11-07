"""macOS menu bar: adds "Settings… (⌘,)" to the app menu, next to the Apple logo.

Optional and best effort: it needs PyObjC (installed together with ``pywebview`` on macOS). If anything
is missing the window works exactly as before, only without the menu item.
"""
import sys

LABELS = {"tr": "Ayarlar…", "en": "Settings…"}
_keep = []  # PyObjC menu targets are weak references: keep ours alive for the life of the program


def label(language):
    return LABELS["tr" if str(language).lower().startswith("tr") else "en"]


def install(window):
    """Add the menu item. Returns True if it was added. Safe to call from any thread."""
    if sys.platform != "darwin":
        return False
    try:
        from AppKit import NSApp, NSMenuItem
        from Foundation import NSLocale, NSObject
        from PyObjCTools import AppHelper
    except ImportError:
        return False

    class SettingsTarget(NSObject):
        def openSettings_(self, sender):  # noqa: N802 (Objective-C selector name)
            window.evaluate_js("document.querySelector('#cfg') && document.querySelector('#cfg').click()")

    language = (NSLocale.preferredLanguages() or ["en"])[0]
    target = SettingsTarget.alloc().init()
    _keep.append(target)

    def add():
        main = NSApp.mainMenu()
        if main is None or main.numberOfItems() == 0 or main.itemAtIndex_(0).submenu() is None:
            return
        app_menu = main.itemAtIndex_(0).submenu()
        if app_menu.indexOfItemWithTarget_andAction_(target, "openSettings:") >= 0:
            return
        item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(label(language), "openSettings:", ",")
        item.setTarget_(target)
        # after "About …" and its separator when the menu has them, else right at the top
        index = 2 if app_menu.numberOfItems() > 2 and app_menu.itemAtIndex_(1).isSeparatorItem() else 1
        index = min(index, app_menu.numberOfItems())
        app_menu.insertItem_atIndex_(item, index)
        app_menu.insertItem_atIndex_(NSMenuItem.separatorItem(), index + 1)

    AppHelper.callAfter(add)  # AppKit objects may only be touched on the main thread
    return True
