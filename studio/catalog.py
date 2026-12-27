"""Explicit Studio inventory. Importing this module never loads a game or a policy."""
from typing import NamedTuple


class Entry(NamedTuple):
    level: str
    clock: bool
    decision: str
    variation: str


CATALOG = {
    'berry_basket': Entry('Elementary', False, 'Intercept without touching spikes', 'fruit lanes and hazard timing'),
    'mirror_moth': Entry('Elementary', False, 'Repeat a visual sequence', 'ordered flashes'),
    'pocket_putt': Entry('Elementary', False, 'Choose power and correct the roll', 'cup distance and terrain'),
    'soundings_lab': Entry('Advanced', False, 'Test testimony and narrow suspects', 'kit pairs and reliability'),
    'sailcloth': Entry('Advanced', True, 'Tack, trim and steer around shoals', 'wind reversals and courses'),
    'foundry_line': Entry('Advanced', True, 'Schedule shared tools under heat limits', 'order bands and deadlines'),
    'load_choir': Entry('Advanced', False, 'Move braces under shifting loads', 'axle balance and deck strength'),
    'far_lanterns': Entry('Advanced', False, 'Decode and warn a pilot', 'signals and blocked offers'),
    'borrowed_rooms': Entry('Advanced', False, 'Probe connected latches before carrying glass', 'bell effects and room links'),
    'cloud_hopper': Entry('Elementary', True, 'Time takeoff from moving ledges', 'platform gaps and motion'),
    'orbit_breaker': Entry('Elementary', True, 'Deflect sparks toward moving targets', 'angles and rotation'),
    'paint_parade': Entry('Elementary', False, 'Sort masks by the examples', 'features and active category'),
    'little_courier': Entry('Elementary', True, 'Deliver parcels through crossing traffic', 'destinations and traffic gaps'),
    'tangle_tail': Entry('Elementary', True, 'Thread rings without trapping the tail', 'ring locations and body path'),
    'pop_garden': Entry('Elementary', True, 'Pick ripe flowers without disturbing pollinators', 'bud order and visitors'),
    'dust_circuit': Entry('Intermediate', True, 'Brake for corners and pass rivals', 'bend sequence and rivals'),
    'deep_salvage': Entry('Intermediate', True, 'Recover cargo and return before air runs out', 'cargo positions and buoyancy'),
    'clockwork_castle': Entry('Intermediate', True, 'Dodge attacks and counter at the right time', 'enemy patterns'),
    'parcel_panic': Entry('Intermediate', False, 'Stack uneven parcels without tipping', 'parcel shapes and mass'),
    'forest_watch': Entry('Intermediate', True, 'Evade patrols with cover and distractions', 'visibility and patrol routes'),
    'rift_runner': Entry('Intermediate', True, 'Evade projectiles while lining up shots', 'targets and firing patterns'),
    'paper_town': Entry('Advanced', False, 'Connect growing neighbourhoods to services', 'land and demand'),
    'wildering': Entry('Advanced', False, 'Prepare shelter and supplies before weather changes', 'weather and resources'),
    'crownfall': Entry('Advanced', False, 'Outmanoeuvre a responding opponent', 'units and terrain'),
    'signal_garden': Entry('Advanced', False, 'Wire sensors into a working irrigation system', 'sensor streams and logic'),
    'frontier_exchange': Entry('Advanced', False, 'Negotiate for a profitable inventory', 'preferences and prices'),
    'odd_machine': Entry('Advanced', False, 'Probe an unknown machine before committing', 'hidden transition rules'),
    'deskbound': Entry('Intermediate', False, 'Manage overlapping windows and files', 'tasks and focus'),
    'strange_alphabet': Entry('Advanced', False, 'Translate new phrases from examples', 'symbol meanings and order'),
    'wild_orchard': Entry('Advanced', False, 'Manage growth across seasons', 'orchard ecology'),
}
GAMES = tuple(CATALOG)
STARTERS = tuple(k for k, v in CATALOG.items() if v.level == 'Elementary')
CLOCK_GAMES = tuple(k for k, v in CATALOG.items() if v.clock)
