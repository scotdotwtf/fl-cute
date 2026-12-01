# name= ☆ (ᡣ • . • ) ♡ 

# your settings live in this file, change whatever you like and hit "Reload script".
# updating? only replace cute_heart.py (keep it in this same folder) and your settings stay put.

# ============================ settings ============================

# --- colors ---------------------------------------------------------

COLOR_MODE = "GRADIENT"          # "SOLID", "RAINBOW" or "GRADIENT"
SOLID_COLOR = "#FF65BB"          # the solid color (rainbow starts from it too)

GRADIENTS = [                    # lists of 2+ hex colors, add as many as you like
    ["#ff65bb", "#656fff"],
    ["#f7f0ac", "#acf7f0", "#f0acf7"],
    ["#3B254B", "#7303c0", "#ec38bc", "#ffe1f7"],
    ["#ef32d9", "#89fffd"],
    ["#fcb0f3", "#3d05dd"],
    ["#83f5e5", "#e761bd"],
    ["#fca3f5", "#ff41cf", "#6b1955"],
    ["#DC4AFF", "#4AE4FF"]

]
GRADIENT = "RANDOM"              # "RANDOM" or a number ("1" = the first one above)
GRADIENT_MODE = "MIRRORED"       # "MIRRORED" = fade there and back, "CYCLE" = flow into the next gradient
LOOP_COUNT = 30                  # items per loop, bigger = slower shift
RANDOM_START = True              # start at a random spot in the loop
PRIORITY = "ORDER"               # "ORDER" = one gradient in the order you added things, "PICKER" = each list gets its own

# --- what gets colored ----------------------------------------------

COLOR_PLAYLIST_TRACKS = True     # playlist tracks fl auto-named after a plugin
COLOR_ALL_TRACKS = False         # ⚠️ buggy :< every playlist track by position, just for looks
COLOR_MIXER_TRACKS = True        # the mixer track a channel is routed to
NAME_MIXER_TRACKS = True         # name that mixer track after the channel
MATCH_PATTERN_AND_CHANNEL = True # a plugin and its pattern share one color
SAVE_PER_PROJECT = True          # remember your cute commands inside each project

# --- mixer routing --------------------------------------------------

AUTO_ROUTE_SAMPLES = False       # ⚠️ experimental :< only uses inserts that exist
AUTO_ROUTE_ON_REFRESH = False     # also route unrouted audio clips on cute.refresh()
RESET_MIXER_ON_DELETE = True     # free the mixer track when its channel is deleted

# --- nerdy stuff ----------------------------------------------------

BLEND = 0.2                      # cycle: share of each loop spent fading into the next gradient
RETRY_SECONDS = 3.0              # stop trying to color something after this long
SETTLE_SECONDS = 1.0             # leave a color alone once it held this long (keeps undo clean)
MAX_ATTEMPTS = 1                 # tries per item
SAVE_DELAY = 5.0                 # wait this long after new items before saving
AUTO_ROUTE_DELAY = 0.5           # let fl route things itself first
MAX_INSERT_TRACK = 125           # highest mixer insert the router may use
PLAYLIST_SCAN_TRACKS = 64        # how many playlist tracks to check
PLAYLIST_SCAN_INTERVAL = 0.25    # seconds between checks
DEBUG = False

# ====================================================================
# nothing to edit below this line

import sys

try:
    sys.modules.pop("cute_heart", None)          # always load the fresh copy
    import cute_heart
    cute_heart.load(globals())                   # hands your settings to the engine
    from cute_heart import OnInit, OnIdle, OnProjectLoad, cute
except ImportError:
    print("cute: can't find cute_heart.py, it has to sit in the same folder as device_Cute.py")
