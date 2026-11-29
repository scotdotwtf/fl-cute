#     へ    /|、 ♡ 
#   ૮ - ՛ )(˚ˎ。7    
#   / ⁻ ៸| |、˜〵     
# 乀(ˍ,ل ل じし ˍ,)ノ 

# cute_heart.py: the engine behind device_Cute.py
# nothing to edit in here! your settings live in device_Cute.py, so you can swap this
# file for a newer one and keep them.

import os
import time
import colorsys
import random
import patterns
import channels
import mixer
import midi
import utils
import playlist

# ---- default settings (device_Cute.py overrides these, anything it leaves out falls back to these) ----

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

SETTING_NAMES = tuple(k for k in list(globals()) if k.isupper())   # every default above

VERSION = "1.0"

BANNER = """
                             *
                            **
                            **
           **   ****      ********
   ****     **    ***  * ********     ***
  * ***  *  **     ****     **       * ***
 *   ****   **      **      **      *   ***
**          **      **      **     **    ***
**          **      **      **     ********
**          **      **      **     *******
**          **      **      **     **
***     *    ******* **     **     ****    *
 *******      *****   **     **     *******
  *****                              *****
            fl ☆ (ᡣ • . • ) ♡
"""

# channel types that get colored / routed (plugins are colored on purpose: fl copies
# a channel's color onto its mixer and playlist track)
COLORED_TYPES = tuple(getattr(midi, name, num) for name, num in (
    ("CT_Sampler", 0), ("CT_Hybrid", 1), ("CT_GenPlug", 2),
    ("CT_Layer", 3), ("CT_AudioClip", 4), ("CT_AutoClip", 5)))
AUTO_ROUTE_TYPES = (midi.CT_Sampler, midi.CT_AudioClip)
REFRESH_ROUTE_TYPES = (midi.CT_AudioClip,)

# ====================================================================


def out(*a):
    """print() that never crashes on characters the output window can't show (e.g. on Windows)."""
    try:
        print(*a)
    except UnicodeEncodeError:
        print(*(str(x).encode("ascii", "replace").decode("ascii") for x in a))

def log(*a):
    if DEBUG:
        out("AutoColor:", *a)


# ---------------- runtime overrides (session only) ----------------
# The "cute" commands change these, never the settings above. They reset whenever
# FL restarts, the script reloads, or a project finishes loading.

rt = {}

def reset_runtime():
    rt["mode"] = COLOR_MODE
    rt["solid"] = SOLID_COLOR
    rt["gradient"] = GRADIENT
    rt["loop"] = LOOP_COUNT
    rt["priority"] = PRIORITY
    rt["offset"] = random.randrange(max(LOOP_COUNT, 1)) if RANDOM_START else 0

reset_runtime()

def say(*a):
    out("cute:", *a)


# ---------------- color helpers ----------------

def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def rgb_to_fl(r, g, b):
    return utils.RGBToColor(int(round(r)), int(round(g)), int(round(b)))

def same(a, b):
    return (a & 0xFFFFFF) == (b & 0xFFFFFF)

def solid_color(step):
    return rgb_to_fl(*hex_to_rgb(rt["solid"]))

def rainbow_color(step):
    r, g, b = (v / 255.0 for v in hex_to_rgb(rt["solid"]))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    n = max(rt["loop"], 1)
    r, g, b = colorsys.hsv_to_rgb((h + (step % n) / n) % 1.0, s, v)
    return rgb_to_fl(r * 255, g * 255, b * 255)

# ---- gradients ----
current_gradient = None    # mirrored: the stops in use
cycle_seq = {}             # cycle: loop number -> gradient index
last_gradient_idx = None   # gradient in use right now (saved with the project)

def pick_gradient(avoid=None):
    """choose a gradient index (0-based), never the same one twice in a row when random"""
    count = len(GRADIENTS)
    choice = str(rt["gradient"]).strip().upper()
    if choice == "RANDOM":
        options = [i for i in range(count) if i != avoid] or list(range(count))
        return random.choice(options)
    try:
        n = int(choice)
        if 1 <= n <= count:
            return n - 1
    except ValueError:
        pass
    log("bad gradient value", rt["gradient"], "- using 1")
    return 0

def stops_of(idx):
    return [hex_to_rgb(c) for c in GRADIENTS[idx]]

def blend(a, b, f):
    return tuple(a[k] + (b[k] - a[k]) * f for k in range(3))

def along(stops, p):
    """color p (0 to 1) of the way along a list of stops"""
    pos = max(0.0, min(p, 1.0)) * (len(stops) - 1)
    i = min(int(pos), len(stops) - 2)
    return blend(stops[i], stops[i + 1], pos - i)

def mirrored_stops():
    global current_gradient, last_gradient_idx
    if current_gradient is None:
        last_gradient_idx = pick_gradient(last_gradient_idx)
        current_gradient = stops_of(last_gradient_idx)
        log("gradient", last_gradient_idx + 1)
    return current_gradient

def cycle_gradient(k):
    if k not in cycle_seq:
        cycle_seq[k] = pick_gradient(cycle_seq.get(k - 1, last_gradient_idx))
        log("gradient", cycle_seq[k] + 1, "for loop", k)
    return cycle_seq[k]

def gradient_color(step):
    global last_gradient_idx
    n = max(rt["loop"], 2)

    if str(GRADIENT_MODE).upper() == "MIRRORED":
        up = n // 2                                         # steps going there
        down = n - up                                       # steps coming back
        s = step % n
        t = s / float(up) if s < up else 1.0 - (s - up) / float(down)    # 0 -> 1 -> 0
        return rgb_to_fl(*along(mirrored_stops(), t))

    # cycle: walk the gradient once, then fade from its last color into the next one's first
    k, s = divmod(step, n)
    here = cycle_gradient(k)
    last_gradient_idx = here
    stops = stops_of(here)
    t = s / float(n)
    fade = min(max(BLEND, 0.0), 0.9)
    if fade == 0 or t < 1 - fade:
        return rgb_to_fl(*along(stops, t / (1 - fade)))
    nxt = stops_of(cycle_gradient(k + 1))
    return rgb_to_fl(*blend(stops[-1], nxt[0], (t - (1 - fade)) / fade))

MODES = {
    "SOLID": solid_color,
    "RAINBOW": rainbow_color,
    "GRADIENT": gradient_color,
}

# Shared by patterns and samples so the whole project moves through the colors together
item_count = 0

def next_color():
    global item_count
    fn = MODES.get(str(rt["mode"]).upper(), solid_color)
    color = fn(item_count + rt["offset"])
    item_count += 1
    return color

def peek_color(step):
    """color for a step without using it up or moving the saved gradient"""
    global last_gradient_idx
    keep = last_gradient_idx
    color = MODES.get(str(rt["mode"]).upper(), solid_color)(step)
    last_gradient_idx = keep
    return color


# ---------------- state ----------------

known_patterns = 0
handled_channels = set()   # global channel indexes that already got a color
channel_colors = {}        # global index -> color we assigned
last_target = {}           # global index -> last seen mixer track
pending_patterns = {}      # pattern index -> entry
pending_channels = {}      # global index -> entry
pending_routing = {}       # global index -> entry
pending_autoroute = {}     # global index -> entry (waiting to be sent to a free mixer track)
route_limit = None         # highest mixer insert that really exists (learned if FL clamps a route)
no_free_warned = False
auto_routed = {}           # global index -> (mixer track, original name, original color) for tracks WE routed
prev_names = []            # channel names last tick, used to work out which channel was deleted
colored_tracks = {}        # playlist track index -> name we colored it for
last_scan = 0.0


# ---------------- retry bookkeeping ----------------

def new_entry(now, color=None):
    return {"deadline": now + RETRY_SECONDS, "color": color, "tries": 0, "stable": None}

def retry_step(e, now, matches, apply):
    """One tick for a pending item. Returns True when we're finished with it.

    - Applies only while the value is wrong, at most MAX_ATTEMPTS times.
    - Once the value has held for SETTLE_SECONDS we stop for good, so later
      undos / manual edits are never overridden and no extra undo steps pile up.
    """
    if now > e["deadline"]:
        return True
    if matches():
        if e["stable"] is None:
            e["stable"] = now
        return now - e["stable"] >= SETTLE_SECONDS
    e["stable"] = None
    if e["tries"] >= MAX_ATTEMPTS:
        return True
    apply()
    e["tries"] += 1
    return False


# ---------------- mixer / playlist ----------------

def mixer_target(i):
    t = channels.getTargetFxTrack(i, True)
    return t if (t is not None and t > 0) else None   # 0 = master / unrouted

def mixer_matches(i):
    t = mixer_target(i)
    if t is None:
        return True                                    # nothing to do yet
    if NAME_MIXER_TRACKS and mixer.getTrackName(t) != channels.getChannelName(i, True):
        return False
    color = channel_colors.get(i)
    if COLOR_MIXER_TRACKS and color is not None and not same(mixer.getTrackColor(t), color):
        return False
    return True

def apply_mixer(i):
    """Name/color the mixer track this channel is routed to."""
    t = mixer_target(i)
    if t is None:
        return
    if NAME_MIXER_TRACKS:
        name = channels.getChannelName(i, True)
        if mixer.getTrackName(t) != name:
            mixer.setTrackName(t, name)
            log("named mixer track", t, name)
    color = channel_colors.get(i)
    if COLOR_MIXER_TRACKS and color is not None:
        if not same(mixer.getTrackColor(t), color):
            mixer.setTrackColor(t, color)
            log("colored mixer track", t)

def mixer_track_is_free(t, used):
    """An insert nobody uses: no channel routed to it, default name, empty FX slots."""
    if t in used:
        return False
    name = mixer.getTrackName(t)
    if name not in ("", "Insert %d" % t):
        return False
    for slot in range(10):
        try:
            if mixer.isTrackPluginValid(t, slot):
                return False
        except Exception:
            break                                      # can't check slots, rely on the other tests
    return True

def last_insert_track():
    """Highest insert that exists in this project."""
    try:
        last = mixer.getTrackInfo(midi.TN_LastIns)
    except Exception:
        last = None
    if last is None or last < 1:
        last = mixer.trackCount() - 1
    last = min(last, MAX_INSERT_TRACK)
    if route_limit is not None:
        last = min(last, route_limit)
    return last

def find_free_mixer_track():
    used = set()
    for c in range(channels.channelCount(True)):
        target = channels.getTargetFxTrack(c, True)
        if target is not None:
            used.add(target)
    for t in range(1, last_insert_track() + 1):
        if mixer_track_is_free(t, used):
            return t
    return None

def route_to_free_track(i):
    global route_limit, no_free_warned
    t = find_free_mixer_track()
    if t is None:
        if not no_free_warned:
            say("no free mixer insert left (add more inserts in the mixer)")
            no_free_warned = True
        return False
    before = channels.getTargetFxTrack(i, True)
    auto_routed[i] = (t, mixer.getTrackName(t), mixer.getTrackColor(t))   # remember how it looked
    channels.setTargetFxTrack(i, t, True)
    if channels.getTargetFxTrack(i, True) != t:
        # FL clamped the route, so that insert doesn't exist. Undo and stop using it.
        channels.setTargetFxTrack(i, before if before is not None else 0, True)
        auto_routed.pop(i, None)
        route_limit = t - 1
        say("this mixer only has", t - 1, "inserts, can't route further")
        return False
    no_free_warned = False
    try:
        mixer.afterRoutingChanged()
    except Exception:
        pass
    log("routed channel", i, "to mixer track", t)
    return True

def remap_index(i, removed):
    return i - sum(1 for r in removed if r < i)

def remap_dict(d, removed):
    new = {}
    for k, v in d.items():
        if k not in removed:
            new[remap_index(k, removed)] = v
    d.clear()
    d.update(new)

def handle_deleted(prev, cur):
    """Channels were deleted: restore tracks we auto-routed, and shift our per-channel memory."""
    removed = []
    j = 0
    for k, name in enumerate(prev):
        if j < len(cur) and cur[j] == name:
            j += 1
        else:
            removed.append(k)
    if len(removed) != len(prev) - len(cur):
        removed = list(range(len(cur), len(prev)))             # couldn't tell, assume the last ones

    if RESET_MIXER_ON_DELETE:
        still_used = set()
        for c in range(channels.channelCount(True)):
            target = channels.getTargetFxTrack(c, True)
            if target is not None:
                still_used.add(target)
        for r in removed:
            if r in auto_routed:
                t, name, color = auto_routed[r]
                if t not in still_used:
                    mixer.setTrackName(t, name)
                    mixer.setTrackColor(t, color)
                    say("channel deleted, reset mixer track", t)

    for d in (channel_colors, last_target, auto_routed, pending_channels, pending_routing, pending_autoroute):
        remap_dict(d, removed)
    old = set(handled_channels)
    handled_channels.clear()
    handled_channels.update(remap_index(i, removed) for i in old if i not in removed)

position_colors = {}        # playlist track -> color we gave it by position
default_track_color = None  # what an untouched playlist track looks like

def color_track_by_position(t):
    """give an untouched (or script-colored) track the color for its position"""
    global default_track_color
    try:
        if default_track_color is None:
            default_track_color = playlist.getTrackColor(MARKER_TRACK - 1)   # far away, nobody touched it
        cur = playlist.getTrackColor(t)
        want = peek_color(t - 1 + rt["offset"])
        mine = position_colors.get(t)
        if (same(cur, default_track_color) or (mine is not None and same(cur, mine))) and not same(cur, want):
            playlist.setTrackColor(t, want)
            position_colors[t] = want
    except Exception:
        pass

def scan_playlist(now):
    """color playlist tracks named after a channel (and, optionally, every track by position)"""
    global last_scan
    if now - last_scan < PLAYLIST_SCAN_INTERVAL:
        return
    last_scan = now

    name_to_color = {}
    for i in range(channels.channelCount(True)):
        if i in pending_channels:
            continue                                       # still being colored, try next scan
        color = channel_colors.get(i)
        if color is None:
            color = channels.getChannelColor(i, True)      # channel from before the script ran
        name_to_color[channels.getChannelName(i, True)] = color

    for t in range(1, PLAYLIST_SCAN_TRACKS + 1):          # playlist tracks are 1-based
        name = playlist.getTrackName(t)
        color = name_to_color.get(name) if COLOR_PLAYLIST_TRACKS else None
        if color is None:
            colored_tracks.pop(t, None)                    # renamed/cleared, forget it
            if COLOR_ALL_TRACKS:
                color_track_by_position(t)
            continue
        if colored_tracks.get(t) == name:
            continue                                       # already done, don't fight manual edits
        playlist.setTrackColor(t, color)
        colored_tracks[t] = name
        log("colored playlist track", t, name)


# ---------------- reapply everything / "cute" commands ----------------

reapply_request = None     # set by the commands, handled on the next idle tick

def request_reapply(req=None):
    global reapply_request
    reapply_request = req or {}

def paint_channel(i, color, route):
    """color one channel (and its mixer track), optionally route it. True if it got routed."""
    channel_colors[i] = color
    handled_channels.add(i)
    ctype = channels.getChannelType(i, True)
    if ctype in COLORED_TYPES:
        channels.setChannelColor(i, color, True)
    routed_now = False
    if (route and AUTO_ROUTE_ON_REFRESH and mixer_target(i) is None
            and ctype in REFRESH_ROUTE_TYPES):
        routed_now = route_to_free_track(i)      # only unrouted audio clips, never an existing route
    last_target[i] = channels.getTargetFxTrack(i, True)
    apply_mixer(i)
    return routed_now

def reapply_all(req):
    """Recolor every existing pattern, channel, mixer track and playlist track."""
    global item_count, current_gradient, last_scan
    mode = str(rt["mode"]).upper()
    pc = patterns.patternCount()
    cc = channels.channelCount(True)
    route = req.get("route", True)

    # in-flight "new item" retries would fight the new colors
    pending_patterns.clear()
    pending_channels.clear()
    pending_routing.clear()
    pending_autoroute.clear()

    if not req.get("keep_gradient"):
        current_gradient = None         # pick fresh gradients (never the same as last time)
        cycle_seq.clear()

    audio_clip = getattr(midi, "CT_AudioClip", 4)
    routed = 0

    if str(rt["priority"]).upper() == "ORDER":
        # one shared sequence in the order things were added (channel order), a plugin and
        # its same-named pattern share a step, leftover patterns go last
        pattern_at = {}
        for p in range(1, pc + 1):
            try:
                pattern_at.setdefault(patterns.getPatternName(p), p)
            except Exception:
                pass
        done = set()
        item_count = 0
        for i in range(cc):
            color = next_color()
            p = pattern_at.get(channels.getChannelName(i, True))
            if (MATCH_PATTERN_AND_CHANNEL and p is not None and p not in done
                    and channels.getChannelType(i, True) != audio_clip):
                patterns.setPatternColor(p, color)
                done.add(p)
            routed += 1 if paint_channel(i, color, route) else 0
        for p in range(1, pc + 1):
            if p not in done:
                patterns.setPatternColor(p, next_color())
    else:
        # picker: patterns get their own gradient, channels get theirs
        pattern_colors = {}                 # pattern name -> color, so plugin channels can match
        item_count = 0
        for p in range(1, pc + 1):
            color = next_color()
            patterns.setPatternColor(p, color)
            try:
                pattern_colors[patterns.getPatternName(p)] = color
            except Exception:
                pass
        item_count = 0
        for i in range(cc):
            color = None
            if MATCH_PATTERN_AND_CHANNEL and channels.getChannelType(i, True) != audio_clip:
                color = pattern_colors.get(channels.getChannelName(i, True))   # plugin + its pattern
            if color is None:
                color = next_color()
            routed += 1 if paint_channel(i, color, route) else 0

    item_count = max(pc, cc)            # new items continue after the existing ones
    colored_tracks.clear()              # let the playlist scan recolor tracks
    last_scan = 0.0
    say("reapplied", mode, "to", pc, "patterns and", cc, "channels" + (", routed %d audio clips" % routed if routed else ""))

def process_request():
    global reapply_request
    if reapply_request is None:
        return
    req, reapply_request = reapply_request, None
    try:
        reapply_all(req)
        save_if_changed(time.time(), True)
    except RuntimeError as e:
        if "unsafe" in str(e).lower():
            reapply_request = req               # fl was busy, run it again next tick
        else:
            say("reapply failed:", e)
    except Exception as e:
        say("reapply failed:", e)

def valid_hex(h):
    h = str(h).strip().lstrip("#")
    if len(h) != 6:
        return None
    try:
        int(h, 16)
    except ValueError:
        return None
    return "#" + h

class Cute:
    """Type these in the script output command bar, e.g.  cute.gradient(3)"""

    def refresh(self, *_):
        mode = str(rt["mode"]).upper()
        if mode == "GRADIENT":
            rt["gradient"] = "RANDOM"                       # new gradient, different from the last
            request_reapply()
        elif mode == "RAINBOW":
            options = [n for n in range(max(LOOP_COUNT // 2, 6), LOOP_COUNT * 2 + 1) if n != rt["loop"]]
            rt["loop"] = random.choice(options)                 # a new rainbow length
            request_reapply()
        else:
            request_reapply()

    def gradient(self, number=None, steps=None):
        # number: which gradient (1, 2, 3...), or None / "random" for a random one
        # steps:  items per full round trip (like LOOP_COUNT), or None for the script's value
        if number is None or str(number).strip().lower() == "random":
            choice = "RANDOM"
        else:
            try:
                n = int(number)
            except ValueError:
                n = 0
            if not 1 <= n <= len(GRADIENTS):
                say("pick a gradient from 1 to", len(GRADIENTS), "(or 'random')")
                return
            choice = str(n)

        if steps is None:
            loop = LOOP_COUNT
        else:
            try:
                loop = int(steps)
            except ValueError:
                loop = 0
            if loop < 2:
                say("steps must be 2 or more")
                return

        rt["gradient"] = choice
        rt["loop"] = loop
        rt["mode"] = "GRADIENT"
        request_reapply()

    def solid(self, hex_code=None):
        if hex_code is None:
            rt["solid"] = SOLID_COLOR
        else:
            h = valid_hex(hex_code)
            if h is None:
                say("not a valid hex color, try cute.solid('#FF65BB')")
                return
            rt["solid"] = h
        rt["mode"] = "SOLID"
        request_reapply()

    def rainbow(self, steps=None):
        # steps: items per full rainbow (like LOOP_COUNT), or None for the script's value
        if steps is None:
            loop = LOOP_COUNT
        else:
            try:
                loop = int(steps)
            except ValueError:
                loop = 0
            if loop < 2:
                say("steps must be 2 or more")
                return
        rt["loop"] = loop
        rt["mode"] = "RAINBOW"
        request_reapply()

    def offset(self, steps=None):
        """Shift where the gradient / rainbow starts, in items. Negative numbers shift backwards."""
        if steps is None:
            say("offset is", rt["offset"])
            return
        try:
            n = int(steps)
        except ValueError:
            say("offset needs a whole number, e.g. cute.offset(5)")
            return
        rt["offset"] = n
        request_reapply({"keep_gradient": True, "route": False})   # same gradient, just shifted

    def priority(self, which=None):
        """order = one gradient in the order you added things, picker = each list gets its own."""
        if which is None:
            say("priority is", rt["priority"])
            return
        which = str(which).strip().upper()
        if which not in ("ORDER", "PICKER"):
            say("priority is 'order' or 'picker'")
            return
        rt["priority"] = which
        request_reapply({"keep_gradient": True, "route": False})

    def status(self, *_):
        """Show what this project has saved."""
        track = marker_track()
        try:
            raw = playlist.getTrackName(track)
        except Exception as e:
            raw = "(unreadable: %s)" % e
        say("saving is", "on" if SAVE_PER_PROJECT else "off", "| settings live in playlist track", track)
        say("that track's name:", repr(raw))
        say("current:", encode_state())

    def forget(self, *_):
        """Back to the script's settings for this project, and reapply."""
        reset_state()
        request_reapply()

    def help(self, *_):
        lines = [
            "",
            " ☆ (ᡣ • o • ) commands ♡",
            "",
            "cute.refresh()                  shuffle the colors / reapply everything",
            "cute.gradient(number, steps)    number = which one, steps = items per loop",
            "cute.solid(hex)                 solid color mode, e.g. cute.solid('#FF65BB')",
            "cute.rainbow(steps)             rainbow mode; steps = items per loop",
            "cute.offset(steps)              shift where the gradient/rainbow starts (0 = default)",
            "cute.priority(which)            'order' = gradient follows order of what u add, 'picker' = gradient follows order of midi and samples seperately",
            "cute.status()                   show what this project has saved",
            "cute.forget()                   back to the script's settings",
            "cute.help()                     show this list",
            "",
        ]
        for line in lines:
            if line != lines[1]:
                out(f"  {line}")
            else:
                out(line)

cute = Cute()


# ---------------- per-project memory ----------------
# FL doesn't tell scripts the project's name, and scripts can't store data in the project
# directly. So the settings are written into the NAME of the last playlist track (track 500),
# which is saved inside the .flp. Opening the project (or a Save As copy) brings them back.

MARKER_TRACK = 500
MARKER_PREFIX = "cute:"

last_written = None        # marker text we last wrote / read
dirty_since = None         # when the state last started differing from last_written
pending_load_at = None     # when to read the marker for the project that just opened
project_ready = False      # True once the marker has been read (saving waits for this)
loading = False
loading_since = 0.0

def marker_track():
    try:
        return min(MARKER_TRACK, playlist.trackCount())
    except Exception:
        return MARKER_TRACK

def encode_state():
    gi = "" if last_gradient_idx is None else str(last_gradient_idx)
    parts = [
        "mode=%s" % rt["mode"], "grad=%s" % rt["gradient"], "loop=%d" % rt["loop"],
        "off=%d" % rt["offset"], "pri=%s" % rt["priority"],
        "solid=%s" % rt["solid"].lstrip("#"), "n=%d" % item_count, "gi=%s" % gi,
    ]
    return MARKER_PREFIX + ";".join(parts)

def decode_state(text):
    text = str(text)
    if not text.startswith(MARKER_PREFIX):
        return None
    d = {}
    for part in text[len(MARKER_PREFIX):].split(";"):
        k, _, v = part.partition("=")
        d[k] = v
    try:
        return {
            "mode": d["mode"], "gradient": d["grad"], "loop": int(d["loop"]),
            "offset": int(d["off"]),
            "solid": "#" + d["solid"], "item_count": int(d["n"]), "priority": d.get("pri") or PRIORITY,
            "gradient_idx": int(d["gi"]) if d.get("gi", "") != "" else None,
        }
    except (KeyError, ValueError):
        return None

def read_marker():
    try:
        return decode_state(playlist.getTrackName(marker_track()))
    except Exception:
        return None

def write_marker(text):
    try:
        playlist.setTrackName(marker_track(), text)
        return True
    except Exception as e:
        say("couldn't save settings into the project:", e)
        return False

def load_project_state():
    global last_written, dirty_since, project_ready
    d = read_marker() if SAVE_PER_PROJECT else None
    if d:
        restore_state(d)
        say("project: restored", rt["mode"], "settings")
    else:
        reset_state()
        say("project: no saved settings, using the script's")
    last_written = encode_state()
    dirty_since = None
    project_ready = True

def save_if_changed(now, immediate=False):
    """Write the settings into the project. Item-driven changes wait SAVE_DELAY seconds so we
    don't add an undo step for every new sample; commands save right away."""
    global last_written, dirty_since
    if not SAVE_PER_PROJECT or not project_ready:
        return
    text = encode_state()
    if text == last_written:
        dirty_since = None
        return
    if dirty_since is None:
        dirty_since = now
    if immediate or now - dirty_since >= SAVE_DELAY:
        if write_marker(text):
            last_written = text
        dirty_since = None


def reset_state():
    """Back to the script's own settings with a fresh color sequence."""
    global item_count, current_gradient, last_gradient_idx
    reset_runtime()
    item_count = 0
    current_gradient = None
    last_gradient_idx = None
    cycle_seq.clear()

def restore_state(d):
    global item_count, current_gradient, last_gradient_idx
    reset_state()
    for k in ("mode", "solid", "gradient", "loop", "offset", "priority"):
        if k in d:
            rt[k] = d[k]
    try:
        rt["offset"] = int(rt["offset"])
    except (TypeError, ValueError):
        rt["offset"] = 0
    try:
        item_count = int(d.get("item_count", 0))
    except (TypeError, ValueError):
        item_count = 0
    idx = d.get("gradient_idx")
    if isinstance(idx, int) and 0 <= idx < len(GRADIENTS):
        last_gradient_idx = idx
        if str(GRADIENT_MODE).upper() == "MIRRORED":
            current_gradient = stops_of(idx)
        else:
            cycle_seq[(item_count + rt["offset"]) // max(rt["loop"], 2)] = idx

def sync_project():
    """Mark everything already in the project as handled so it's never recolored."""
    global known_patterns, prev_names, route_limit, no_free_warned, default_track_color
    position_colors.clear()
    default_track_color = None
    route_limit = None
    no_free_warned = False
    prev_names = [channels.getChannelName(i, True) for i in range(channels.channelCount(True))]
    known_patterns = patterns.patternCount()
    handled_channels.clear()
    handled_channels.update(range(channels.channelCount(True)))
    channel_colors.clear()
    last_target.clear()
    pending_patterns.clear()
    pending_channels.clear()
    pending_routing.clear()
    pending_autoroute.clear()
    auto_routed.clear()
    colored_tracks.clear()

# ---------------- FL callbacks ----------------

def OnInit():
    global pending_load_at, project_ready
    random.seed(int(time.time() * 1000000) ^ (os.getpid() << 20))   # fl can start python with the same seed every time
    reset_state()
    sync_project()
    project_ready = False
    pending_load_at = time.time() + 0.5            # read this project's saved settings shortly
    log("synced:", known_patterns, "patterns,", len(handled_channels), "channels")

def OnProjectLoad(status):
    global loading, loading_since, pending_load_at, project_ready
    if status == 0:
        loading = True
        loading_since = time.time()
    elif status == 100:
        sync_project()                             # opening a project must not recolor its contents
        project_ready = False
        pending_load_at = time.time() + 0.5        # then read the new project's saved settings
        loading = False

def OnIdle():
    try:
        idle_tick()
    except RuntimeError as e:
        if "unsafe" not in str(e).lower():
            raise
        log("fl said wait, trying again next tick")   # it refuses some calls mid-action (drags, loading...)

def idle_tick():
    global known_patterns, loading, prev_names, pending_load_at
    now = time.time()

    if loading:
        if now - loading_since < 30:
            return                                  # project is loading, don't touch anything
        loading = False

    if pending_load_at is not None and now >= pending_load_at:
        pending_load_at = None
        load_project_state()
    process_request()

    # ---- a plugin dropped on the playlist makes a pattern AND a channel at the same time ----
    shared = {}
    if MATCH_PATTERN_AND_CHANNEL:
        new_pats = list(range(known_patterns + 1, patterns.patternCount() + 1))
        new_chs = [i for i in range(channels.channelCount(True)) if i not in handled_channels]
        for p_idx, c_idx in zip(new_pats, new_chs):
            color = next_color()
            shared[("p", p_idx)] = color
            shared[("c", c_idx)] = color

    # ---- new patterns (1-based) ----
    pc = patterns.patternCount()
    if pc > known_patterns:
        for i in range(known_patterns + 1, pc + 1):
            color = shared.get(("p", i))
            pending_patterns[i] = new_entry(now, color if color is not None else next_color())
            log("new pattern", i)
    known_patterns = pc

    # ---- deleted channels: restore our mixer tracks, keep per-channel memory aligned ----
    cur_names = [channels.getChannelName(i, True) for i in range(channels.channelCount(True))]
    if len(cur_names) < len(prev_names):
        handle_deleted(prev_names, cur_names)
    prev_names = cur_names

    # ---- new channels (0-based, global) ----
    cc = channels.channelCount(True)
    for i in range(cc):
        if i not in handled_channels:
            handled_channels.add(i)
            color = shared.get(("c", i))
            channel_colors[i] = color if color is not None else next_color()
            pending_channels[i] = new_entry(now)
            last_target[i] = channels.getTargetFxTrack(i, True)
            pending_routing[i] = new_entry(now)
            if AUTO_ROUTE_SAMPLES:
                e = new_entry(now)
                e["due"] = now + AUTO_ROUTE_DELAY
                pending_autoroute[i] = e
            log("new channel", i)
    for i in list(handled_channels):      # forget deleted channels
        if i >= cc:
            handled_channels.discard(i)
            channel_colors.pop(i, None)
            last_target.pop(i, None)
            pending_channels.pop(i, None)
            pending_routing.pop(i, None)
            pending_autoroute.pop(i, None)

    # ---- send new, still-unrouted samples to a free mixer track ----
    for i in list(pending_autoroute):
        e = pending_autoroute[i]
        if i >= channels.channelCount(True) or now > e["deadline"]:
            del pending_autoroute[i]
            continue
        if now < e["due"]:
            continue
        if channels.getChannelType(i, True) not in AUTO_ROUTE_TYPES:
            if channels.getChannelType(i, True) is not None and now > e["due"] + 1.0:
                del pending_autoroute[i]             # not a sample; type had time to settle
            continue
        del pending_autoroute[i]
        if mixer_target(i) is None:                   # FL didn't route it itself
            route_to_free_track(i)

    # ---- watch routing on channels we colored (catches drag-onto-track-name) ----
    for i in list(channel_colors):
        t = channels.getTargetFxTrack(i, True)
        if t != last_target.get(i):
            last_target[i] = t
            pending_routing[i] = new_entry(now)
            log("routing changed", i, "->", t)

    # ---- apply pattern colors ----
    for i in list(pending_patterns):
        e = pending_patterns[i]
        if i > patterns.patternCount():
            del pending_patterns[i]
            continue
        def pat_apply(i=i, c=e["color"]):
            patterns.setPatternColor(i, c)
            log("colored pattern", i)
        if retry_step(e, now, lambda i=i, c=e["color"]: same(patterns.getPatternColor(i), c), pat_apply):
            del pending_patterns[i]

    # ---- apply channel colors ----
    for i in list(pending_channels):
        e = pending_channels[i]
        if i >= channels.channelCount(True):
            del pending_channels[i]
            continue
        color = channel_colors[i]
        if channels.getChannelType(i, True) not in COLORED_TYPES:
            if now > e["deadline"]:          # type may not be ready yet, wait it out
                del pending_channels[i]
            continue
        def ch_apply(i=i, c=color):
            channels.setChannelColor(i, c, True)
            log("colored channel", i)
        if retry_step(e, now, lambda i=i, c=color: same(channels.getChannelColor(i, True), c), ch_apply):
            del pending_channels[i]

    # ---- apply mixer track name/color ----
    for i in list(pending_routing):
        if i >= channels.channelCount(True):
            del pending_routing[i]
            continue
        if retry_step(pending_routing[i], now, lambda i=i: mixer_matches(i), lambda i=i: apply_mixer(i)):
            del pending_routing[i]

    # ---- playlist tracks ----
    if COLOR_PLAYLIST_TRACKS or COLOR_ALL_TRACKS:
        scan_playlist(now)

    save_if_changed(now)


# ---------------- hello! (called by device_Cute.py) ----------------

def load(user):
    """take the settings from device_Cute.py, say hi, and mention anything that looks off"""
    g = globals()
    missing = []
    for name in SETTING_NAMES:
        if name in user:
            g[name] = user[name]
        else:
            missing.append(name)
    unknown = [k for k in user if k.isupper() and k not in SETTING_NAMES]

    reset_runtime()                      # redo the starting values with your settings

    log(f"Script started {time.strftime('%H:%M:%S')}")
    # pleae enjoy :3
    out(BANNER)
    say("core v" + VERSION)
    if missing:
        say("new settings your device_Cute.py doesn't have yet (using the defaults):", ", ".join(missing))
        say("copy them from the newest device_Cute.py if you want to change them")
    if unknown:
        say("settings this version doesn't know (ignored):", ", ".join(unknown))
