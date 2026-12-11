"""Dominator set: a 3-player give-and-go offense written as a rule table.

Offense attacks +y. The mark seals the holder's left (x-1), so the force
side is +x and the break side is -x. Offsets are (dx, dy) from the disc
holder in squares (5 yards each).

Base shape: the dump sits 45 degrees back on the force side and the upfield
cutter slightly to the break side. Each catch makes the catcher the new
holder and the others re-take the two slots (the give-and-go reset).
After a negative dump the old thrower strikes to the force side. A disc
trapped on the force sideline exits with a floaty centering pass that B
runs onto, or a super-negative throw.
"""
import itertools, math

BREAK_LINE, MIDDLE, FORCE_LINE = 'break_line', 'middle', 'force_line'

def lane(holder):
    return BREAK_LINE if holder[0] <= 1 else FORCE_LINE if holder[0] >= 8 else MIDDLE

# Where the two receivers stand when nothing is happening.
SLOTS = {
    MIDDLE:     dict(dump=(2, -2),  upfield=(-1, 4)),
    BREAK_LINE: dict(dump=(2, -2),  upfield=(0, 4)),
    FORCE_LINE: dict(dump=(-1, -3), upfield=(-3, 4)),
}

# Named cuts per role: where the receiver is running to (offsets from Will's diagrams).
CUTS = {
    MIDDLE: dict(
        upfield=dict(under=(1, 2), deep=(-2, 8), break_slash=(-3, 3)),
        dump=dict(strike=(3, 4), upline=(2, 2), swing=(-2, -1))),
    BREAK_LINE: dict(
        upfield=dict(under=(1, 2), deep=(0, 8)),
        dump=dict(upline=(2, 2))),
    FORCE_LINE: dict(
        upfield=dict(under=(-1, 2), deep=(-2, 8)),
        dump=dict(center=(-3, -1), super_negative=(-2, -4))),
}

# The order the thrower scans the looks. Deep and break looks first, then the
# force-side strike/upline, then the short under, then the resets.
READ_ORDER = ['deep', 'break_slash', 'strike', 'upline', 'under', 'center', 'swing', 'super_negative']
RESETS = {'swing', 'center', 'super_negative'}

# bar: catch chance a look needs before the thrower takes it.
# score_bar: bar for a catch that scores (the possession ends well).
# min_gain: rows a non-reset look must gain to be worth a throw before the forced turn.
# yards: catch chance traded per row gained, used on the forced turn and when
#   receivers pick which of their cuts to run.
CONFIG = dict(bar=.95, score_bar=.85, min_gain=2, yards=.01)

def spot(holder, offset):
    return [max(0, min(9, holder[0] + offset[0])), max(0, min(19, holder[1] + offset[1]))]

def assign_roles(o):
    """{receiver index: role}, whichever way fills the two slots with less running."""
    s = SLOTS[lane(o[0])]
    cost = lambda dump, up: math.dist(o[dump], spot(o[0], s['dump'])) + math.dist(o[up], spot(o[0], s['upfield']))
    return {1: 'dump', 2: 'upfield'} if cost(1, 2) <= cost(2, 1) else {1: 'upfield', 2: 'dump'}

def step(p, target, blocked):
    """One legal square from p toward target."""
    near = [spot(p, v) for v in itertools.product((-1, 0, 1), repeat=2)]
    return min((q for q in near if q == p or tuple(q) not in blocked), key=lambda q: (math.dist(q, target), q != p))

def looks(o, d, p_catch):
    """Every option this turn: the cut, who runs it, where they end up, and the catch odds."""
    out = []
    for r, role in assign_roles(o).items():
        blocked = {tuple(q) for q in o + d}
        for cut, offset in CUTS[lane(o[0])][role].items():
            target = spot(o[0], offset)
            square = step(o[r], target, blocked)
            moved = [q[:] for q in o]; moved[r] = square
            out.append(dict(cut=cut, role=role, r=r, square=square, target=target, p=p_catch(moved, d, r),
                            gain=square[1] - o[0][1], scores=square[1] >= 17))
    return out

def read_priority(options):
    """Sort the looks into the order the thrower checks them: scores first, then READ_ORDER."""
    return sorted(options, key=lambda k: (not k['scores'], READ_ORDER.index(k['cut'])))

def take(k, cfg):
    """Does this look clear the bar this turn?"""
    if k['scores']: return k['p'] >= cfg['score_bar']
    return k['cut'] not in RESETS and k['p'] >= cfg['bar'] and k['gain'] >= cfg['min_gain']

def decide(o, d, stall, max_hold, p_catch, **overrides):
    """Throw the first look that clears the bar; otherwise hold and keep cutting.

    On the forced turn take the best look by catch chance plus a yards term,
    which is where the resets (swing, centering pass, super negative) come in.
    """
    cfg = {**CONFIG, **overrides}
    value = lambda k: k['p'] + cfg['yards'] * k['gain']
    options = read_priority(looks(o, d, p_catch))
    pick = next((k for k in options if take(k, cfg)), None)
    forced = pick is None and stall == max_hold - 1
    if forced:
        pick = max(options, key=value)
    x = [q[:] for q in o]; roles = assign_roles(o); intents = {}
    for r in (1, 2):
        blocked = {tuple(q) for q in x + d}
        if pick and pick['r'] == r:
            x[r], intents[r] = pick['square'] if tuple(pick['square']) not in blocked or pick['square'] == o[r] else o[r][:], pick['cut']
        else:
            # Keep running the cut that looks best by the same catch-plus-yards value, judged at its destination.
            mine = [k for k in options if k['r'] == r and k['cut'] not in RESETS] or [k for k in options if k['r'] == r]
            best = max(mine, key=lambda k: k['p'] + cfg['yards'] * (k['target'][1] - o[0][1]))
            x[r], intents[r] = step(o[r], best['target'], blocked), best['cut']
    info = dict(forced=forced, action=['hold', 'throw_B', 'throw_C'][pick['r'] if pick else 0], read=pick['cut'] if pick else None,
                lane=lane(o[0]), intents={'B': f"{roles[1]}:{intents[1]}", 'C': f"{roles[2]}:{intents[2]}"})
    return x, (pick['r'] if pick else 0), info
