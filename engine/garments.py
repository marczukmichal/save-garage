# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The clothing catalogue (Save Garage feature module, the Wardrobe and gear section's "Clothing catalogue" part and the
garment details the Outfit editor, Saved outfits and Equip item by hash show). READ ONLY: nothing here reads or writes
a save, and nothing here is evidence for what the editors write. The names found by hashing (garmentdata.FOUND) and the
notes below are for people to read; they are deliberately kept out of itemcatalog, outfitdata.NAMES, equip.EXTRA_NAMES
and equip.NAMED_SLOT, which decide what may be written.

WHAT A GARMENT HASH IS
  The garment's item hash: joaat('garment_s01_<type>_<body>_<model>_<colour>'), body mr1 (Jason's rig) or fr1 (Lucia's),
  model and colour three digits each (docs/outfit-notes.md). The game's 3D files are per model, named
  '<type>_<body>_<model>_<fit and state words>', so a named garment gives its model exactly, and its colour as a number
  only: no source with a licence gives the colours themselves.

WHERE EACH PART COMES FROM (the 'nameFrom' and 'grade' of a garment)
  catalogue   itemcatalog.ITEMS 'n' (names checked against game-written saves when the catalogue was built)
  outfits     outfitdata.NAMES (names of bundled outfit garments, found by hashing)
  search      garmentdata.FOUND: found by hashing the pattern over every real model; grade 'family' (another colour of the
              same model is named too) or 'single'. A decoy run measured about 0.25 false names among the 1,113 searched.
  evidence    EVIDENCE below: what a player's PS5 tests and the game's own outfit lists show, graded 'confirmed'
              (two independent proofs), 'ps5' (seen on a PS5) or 'candidate' (a likely reading, not
              proven). A candidate is never shown as a match.
  Costume pieces (in bundled outfits, no wardrobe row, no name) are listed with the outfits that hold them.

PICTURES (off until the person turns them on; a model's picture, never a match)
  None is bundled. GTA VI Explorer (six.mics.dev) has pictures of the game's drawables; it grants no licence to reuse
  them (its About page says the images belong to Rockstar Games), so the catalogue links to the model's page there
  (garmentdata.LINKS), and only lists the pictures' paths (garment3d.PIECE_THUMBS and MODEL_THUMBS, as the site's own
  lists give them). With pictures turned on, the person's browser loads them from the site, without a referrer.
  'pictures' in build(): the two base addresses, and per model (type_body_number) the customizer's pieces (most-used
  first) and the site's model files (the model page's file first). The page looks a garment up by the model its own
  name gives: a candidate model or a costume piece gets none. Every picture is the model in a colour the site picked:
  the page says which colour and variant the garment is isn't known, and how many pictures its model has.
  'more': the site's other model files (cutscene characters', other bodies'), only for a picture the person picks
  themselves for a garment. That pick stays in their browser, is shown as theirs and changes nothing here.

3D PREVIEW (a link, never a match)
  The site's outfit customizer dresses Jason or Lucia from its address (EXPLORER_LOOK). garment3d.PIECES lists, per
  model, the customizer's pieces; a named garment gets 'piece3d' = [who, piece id, customizer slot, pieces of the model]
  from the first of them (a fixed choice: no source says which drawable, colour or variant a hash is). Only a garment's
  own name gives it a piece: never a candidate model, and never another character's body. The page puts an outfit's
  pieces together and lists the garments it can't show, with the reason.
"""
import re

import equip
import featurelib as fl
import garment3d as G3
import garmentdata as G
import itemcatalog as IC
import outfitdata as D

FEATURE = 'garments'
EXPLORER_ITEM = 'https://six.mics.dev/clothes?item='
EXPLORER_OUTFIT = 'https://six.mics.dev/customize?who=%s&outfit=%d'
EXPLORER_LOOK = 'https://six.mics.dev/customize?who={who}&mix={mix}'   # mix: piece ids joined by '~'
GARMENT = re.compile(r'^garment_s01_([a-z]+)_((?:m|f)[a-z]?[0-9])_([0-9]{3})_([0-9]{3})$')
WHO_CODE = {'L': 'lucia', 'J': 'jason'}
BODY_WHO = {'mr1': 'jason', 'fr1': 'lucia'}
DRAWABLE = re.compile(r'^(?:player_story000_0[01]_)?([a-z]+)_((?:m|f)[a-z]?[0-9])_([0-9]{3})_')   # as garmentdata.LINKS

STATES = {'%08x' % h: w for h, w in equip.STATES.items()}        # StateName words; other StateName hashes in the bundled outfits are unknown words

# a type word's category where the catalogue has no garment of that type: the first prefix that matches
TYPE_RULES = (('piercing', 'piercings'), ('basebottoms', 'bottoms'), ('basetops', 'tops'), ('shoes', 'shoes'),
              ('boots', 'shoes'), ('socks', 'shoes'), ('hat', 'hats'), ('helmet', 'hats'), ('masks', 'hats'),
              ('wrap', 'hats'), ('bandana', 'hats'), ('headphones', 'hats'), ('shades', 'glasses'), ('specs', 'glasses'),
              ('goggles', 'glasses'), ('gloves', 'bags'), ('backpack', 'bags'), ('bag', 'bags'), ('belt', 'bags'),
              ('necklace', 'jewellery'), ('bracelet', 'jewellery'), ('watch', 'jewellery'), ('rings', 'jewellery'),
              ('undies', 'underwear'), ('bra', 'underwear'), ('swimsuit', 'underwear'), ('lingerie', 'underwear'),
              ('pants', 'bottoms'), ('shorts', 'bottoms'), ('skirt', 'bottoms'), ('dress', 'tops'), ('fullbody', 'tops'),
              ('bodice', 'tops'), ('jacket', 'tops'), ('shirt', 'tops'), ('tshirt', 'tops'), ('tanktop', 'tops'),
              ('hoodie', 'tops'), ('sweatshirt', 'tops'), ('gilet', 'tops'), ('armor', 'tops'))
CATEGORIES = ('tops', 'bottoms', 'shoes', 'hats', 'glasses', 'jewellery', 'underwear', 'bags', 'other', 'piercings', 'costume')

# What is known of particular garments beyond their name (docs/outfit-notes.md). 'label' replaces
# the type words on the page; 'models' are candidate 3D models (type_body_number), never shown as the garment's own.
# 'candidate' only where the label is a guess; a costume piece nobody has a reading for has a note only.
EVIDENCE = {
    '5d61ba5b': {'label': 'Fishnet stockings', 'grade': 'confirmed',
                 'note': 'Lucia’s fishnets. Name found by hashing (garment_s01_basebottomstights_fr1_002_001); its model’s 3D file is '
                         'basebottomstights_fr1_002_stockings. The game’s own outfit list for Lucia has an outfit of exactly the '
                         'Cooties look (romper, these stockings, sneakers 4df03376, bandana ba4d4518), and it was seen '
                         'on a PS5.'},
    '4df03376': {'grade': 'confirmed', 'note': 'Sneakers of the Cooties mission outfit: the name has 12 sibling colours in the '
                                               'catalogue, and the game’s outfit for that look has this model.'},
    'ba4d4518': {'label': 'Bandana', 'grade': 'confirmed',
                 'note': 'A bandana over the face, worn “down” in the Cooties mission outfit (the game’s outfit for that look '
                         'has this model). Its state pairs with “raised”, as masks do; no wardrobe row, so not in the catalogue.'},
    'd63d6549': {'label': 'Sports gloves', 'note': 'Jason’s gloves (slotid_wardrobe_gloves). In two PS5 tests (2026-12-02) every saved '
                                                   'outfit holding them was missing from his wardrobe, and in a third, '
                                                   'with them in the worn outfit, they didn’t show.'},
    '51a1206f': {'label': 'Sports gloves', 'note': 'Lucia’s gloves (slotid_wardrobe_gloves).'},
    'bb95c020': {'label': 'Yellow waist bag', 'grade': 'ps5',
                 'note': 'Costume piece. On the PS5, removing it from Jason’s outfit removed his yellow waist bag. Held by '
                         'Jason’s Costume Party and Lucia’s Colossus. Which waist-bag model it uses isn’t known.',
                 'models': ['beltattachmentfannypack_mr1_000', 'beltattachmentfannypack_mr1_002', 'beltattachmentfannypack_fr1_001',
                            'beltattachmentfannypack_fr1_002', 'beltattachmentfannypack_fr1_004']},
    'bdfb6b05': {'label': 'Cape', 'grade': 'ps5',
                 'note': 'Costume piece shared by Jason’s Costume Party and Lucia’s Colossus. Lucia kept the cape with it and without e91b96f1 (PS5 test, 2026-12-02).'},
    'fc317d49': {'label': 'Black gloves', 'grade': 'ps5',
                 'note': 'Costume piece, Jason only (Costume Party). Black gloves showed with it, and no cape (PS5 test, 2026-12-02).'},
    'e91b96f1': {'label': 'Black gloves', 'grade': 'ps5',
                 'note': 'Costume piece, Lucia only (Colossus). Without it she had the cape but no gloves (PS5 test, 2026-12-02).'},
    '5fbc5b9f': {'label': 'Thigh-high boots', 'grade': 'ps5',
                 'note': 'Costume piece, Lucia only: in both Stripper and Colossus, which share only these boots (PS5 test, 2026-12-02).'},
    '9845448e': {'label': 'Motocross goggles', 'grade': 'ps5',
                 'note': 'Part of Jason’s Dirt Bike (PS5 test, 2026-12-02).'},
    '8c81e84d': {'label': 'Motocross chest armour', 'grade': 'ps5',
                 'note': 'Part of Jason’s Dirt Bike (PS5 test, 2026-12-02).'},
    '7a223a03': {'label': 'Motocross arm guards', 'grade': 'ps5',
                 'note': 'Part of Jason’s Dirt Bike (PS5 test, 2026-12-02).'},
    'ec51037d': {'label': 'Motocross long-sleeved top', 'grade': 'ps5',
                 'note': 'Part of Jason’s Dirt Bike (PS5 test, 2026-12-02).'},
    '53a416ea': {'label': 'Motocross gloves, white and dark', 'grade': 'ps5',
                 'note': 'Part of Jason’s Dirt Bike (PS5 test, 2026-12-02).'},
    '49cb59be': {'label': 'Motocross trousers', 'grade': 'ps5',
                 'note': 'Part of Jason’s Dirt Bike (PS5 test, 2026-12-02).'},
    '870b4320': {'label': 'Motocross boots', 'grade': 'ps5',
                 'note': 'Part of Jason’s Dirt Bike (PS5 test, 2026-12-02).'},
    'c3cfb786': {'label': 'SWAT top', 'grade': 'ps5',
                 'note': 'Part of Jason’s SWAT. Its state cuts away what the vest and pads cover (PS5 test, 2026-12-02).'},
    'e49462f2': {'label': 'Tall lace-up boots', 'grade': 'ps5',
                 'note': 'Jason’s Officer XXX (PS5 test, 2026-12-02).'},
    'e928138c': {'label': 'Dark trousers', 'grade': 'ps5',
                 'note': 'Part of Jason’s Police; they replaced the SWAT trousers (PS5 test, 2026-12-02).'},
    'fffc9516': {'label': 'SWAT trousers (likely)', 'grade': 'candidate',
                 'note': 'Part of Jason’s SWAT. Its state cuts away what the pads cover; read from the PS5 test, not shown alone.'},
    '4efa7dce': {'label': 'SWAT boots (likely)', 'grade': 'candidate',
                 'note': 'Part of Jason’s SWAT; read from the PS5 test, not shown alone.'},
    '5599fb5b': {'label': 'SWAT vest (likely)', 'grade': 'candidate',
                 'note': 'Part of Jason’s SWAT; the one piece left for the vest in the PS5 test.'},
    '03b49e0f': {'label': 'Police duty belt', 'grade': 'ps5',
                 'note': 'Part of Jason’s Police: holster, handcuffs and radio, shown without a shirt (PS5 test, 2026-12-02).'},
    '83cab552': {'label': 'Motocross goggles', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Dirt Bike (PS5 test, 2026-12-02).'},
    '1b3f8f56': {'label': 'Motocross chest armour', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Dirt Bike (PS5 test, 2026-12-02).'},
    '57083a58': {'label': 'Motocross arm guards', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Dirt Bike (PS5 test, 2026-12-02).'},
    '18b2f3a2': {'label': 'Motocross top', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Dirt Bike (PS5 test, 2026-12-02).'},
    'd047460f': {'label': 'Motocross gloves, white and dark', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Dirt Bike (PS5 test, 2026-12-02).'},
    '7e7b7381': {'label': 'Motocross trousers', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Dirt Bike (PS5 test, 2026-12-02).'},
    'ea8316ae': {'label': 'Motocross boots', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Dirt Bike (PS5 test, 2026-12-02).'},
    '72e81543': {'label': 'Peaked cap', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Police (PS5 test, 2026-12-02).'},
    'a1f3e038': {'label': 'Police shirt', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Police (PS5 test, 2026-12-02).'},
    '24fa27f3': {'label': 'Police vest', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Police (PS5 test, 2026-12-02).'},
    'bc6fec64': {'label': 'Ripped black jeans', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Police (PS5 test, 2026-12-02).'},
    '013863ac': {'label': 'Lace-up boots', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Police (PS5 test, 2026-12-02).'},
    'bc3515b9': {'label': 'Sunglasses', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Police (PS5 test, 2026-12-02).'},
    'ccffceef': {'label': 'Police duty belt', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Police (PS5 test, 2026-12-02).'},
    '8175868d': {'note': 'Costume piece shared by Costume Party and Colossus, worn with a state whose word '
                                               'isn’t known (9a169951).'},
    '72909e34': {'note': 'Costume piece shared by Costume Party and Colossus.'},
    'b01fda7c': {'note': 'Costume piece shared by Costume Party and Colossus.'},
    'e8b80b13': {'note': 'Costume piece, Jason only (Costume Party).'},
    '5981b546': {'label': 'Choker', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Stripper; shown without the corset in her own outfit (PS5 test, 2026-12-02).'},
    'f00d49e6': {'label': 'Underbust corset', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Stripper (PS5 test, 2026-12-02).'},
    'f8511dd0': {'label': 'Black crew-neck top, long sleeves', 'grade': 'ps5',
                 'note': 'Plain black. Tucked in with the state 7374b376 (tucked_long_tshirt) (PS5 test, 2026-12-03).'},
    'fbb41b17': {'label': 'Black T-shirt with a print', 'grade': 'ps5',
                 'note': 'Tucked in with the state cf0f312f (tucked_short_tshirt) (PS5 test, 2026-12-03).'},
    '6fa0a94b': {'label': 'Black surgical mask', 'grade': 'ps5', 'who': 'jason',
                 'note': 'Costume piece, the model of the blue mask a5897208. The game wrote it into one of Jason’s records itself. Works '
                         'in a saved outfit and on the equipment wheel, and stays on the wheel after a save and load. Not an item: '
                         'the game drops an inventory row for it, so the wardrobe can’t list it (PS5 tests, 2026-12-03).',
                 'models': ['maskssurgical_mr1_000']},
    '7b3dc03d': {'label': 'Black tactical gloves, fingerless', 'grade': 'ps5', 'who': 'jason',
                 'note': 'Costume piece. Works in a saved outfit; the game drops an inventory row for it (PS5 tests, 2026-12-03).',
                 'models': ['glovestactical_mr1_000']},
    'be0ca13f': {'label': 'Black sports gloves', 'grade': 'ps5', 'who': 'jason',
                 'note': 'Costume piece. Works in a saved outfit; the game drops an inventory row for it (PS5 tests, 2026-12-03).',
                 'models': ['glovessports_mr1_001']},
    'fe941ccf': {'note': 'Costume piece of Lucia’s Stripper outfit.'},
    '11a1bdcf': {'label': 'Fishnet sleeves', 'grade': 'ps5',
                 'note': 'Part of Lucia’s Stripper (PS5 test, 2026-12-02).'},
}


def _types():
    t = dict(IC.TYPES)
    t.update(D.TYPES)
    t.update(G.TYPES)
    return t


def _type_cat():
    out = {}
    for e in IC.ITEMS:
        m = GARMENT.match(e.get('n', ''))
        if m:
            out.setdefault(m.group(1), e['cat'])
    return out


def _cat_for(t, cats):
    if t in cats:
        return cats[t]
    return next((c for p, c in TYPE_RULES if t.startswith(p)), 'other')


def _link(name):
    m = GARMENT.match(name or '')
    if not m:
        return None
    d = G.LINKS.get('%s_%s_%s' % m.groups()[:3])
    return d


_PICTURES = []


def pictures():
    """The site's picture paths per model, for the page (see PICTURES above). Built once."""
    if not _PICTURES:
        pieces = {key: [[pid, G3.PIECE_THUMBS[pid]] for pid, _, _ in ps] for models in G3.PIECES.values()
                  for key, ps in models.items()}
        models, more = {}, []
        for name, path in sorted(G3.MODEL_THUMBS.items()):
            m = DRAWABLE.match(name)
            if m:
                models.setdefault('%s_%s_%s' % m.groups(), []).append([name, path])
            else:
                more.append([name, path])
        for key, files in models.items():              # the model page's file first, then by name
            files.sort(key=lambda f: f[0] != G.LINKS.get(key))
        _PICTURES.append({'base': {'piece': G3.PIECE_BASE, 'model': G3.MODEL_BASE}, 'pieces': pieces, 'models': models,
                          'more': more})
    return _PICTURES[0]


def build():
    """Every garment the app knows (the catalogue's wardrobe garments and piercings, the bundled outfits' garments and the
    garments only a name search found), the bundled outfits, the StateName words and the categories, for the page."""
    types, cats = _types(), _type_cat()
    cat = {e['id']: e for e in IC.ITEMS if e['k'] in ('clothing', 'piercing')}
    in_outfits, states = {}, {}
    for o in D.OUTFITS:
        for g, s in o['kits']:
            in_outfits.setdefault(g, []).append(o['id'])
            st = states.setdefault(g, [])
            if s not in st:
                st.append(s)
    extra = {'%08x' % h: n for h, n in equip.EXTRA_NAMES.items()}
    ids = sorted(set(cat) | set(in_outfits) | set(G.FOUND) | set(EVIDENCE))
    who_of = {o['id']: o['who'] for o in D.OUTFITS}
    out = []
    for h in ids:
        e = cat.get(h)
        name, src, grade = None, None, None
        if e and e.get('n'):
            name, src = e['n'], 'catalogue'
        elif h in D.NAMES:
            name, src = D.NAMES[h], 'outfits'
        elif h in extra:
            name, src, grade = extra[h], 'search', 'family'
        elif h in G.FOUND:
            name, src, grade = G.FOUND[h][0], 'search', G.FOUND[h][1]
        m = GARMENT.match(name or '')
        t, body, model, colour = m.groups() if m else (None, None, None, None)
        ev = EVIDENCE.get(h, {})
        grade = ev.get('grade') or grade
        if e:
            who = [WHO_CODE[c] for c in 'LJ' if c in e['c']]
        elif h in in_outfits:
            who = sorted({who_of[o] for o in in_outfits[h]}, key=('lucia', 'jason').index)
        else:
            who = [ev['who']] if ev.get('who') else [BODY_WHO[body]] if body in BODY_WHO else []
        if e:
            category = e['cat']
        elif t:
            category = _cat_for(t, cats)
        else:
            category = 'costume'
        label = ev.get('label') or (types.get(t) or t if t else None)
        if not label:
            label = ('Unnamed piercing' if e['k'] == 'piercing' else 'Unnamed garment') if e else 'Costume piece'
        pieces = G3.PIECES.get(BODY_WHO.get(body), {}).get('%s_%s_%s' % (t, body, model)) if t else None
        g = {'id': h, 'label': label, 'name': name, 'nameFrom': src, 'grade': grade, 'type': t, 'body': body, 'model': model,
             'colour': colour, 'cat': category, 'kind': e['k'] if e else ('clothing' if name else 'costume'), 'who': who,
             'slot': e['s'] if e else None,
             'tags': list(e.get('tg', [])) if e else [], 'inCatalogue': bool(e), 'outfits': in_outfits.get(h, []),
             'states': states.get(h, []), 'note': ev.get('note'), 'link': _link(name),
             'candidates': [G.LINKS[k] for k in ev.get('models', []) if k in G.LINKS],
             'piece3d': [BODY_WHO[body], pieces[0][0], pieces[0][1], len(pieces)] if pieces else None}
        out.append({k: v for k, v in g.items() if v not in (None, [], False) or k in ('who', 'inCatalogue')})
    outfits = [{'id': o['id'], 'who': o['who'], 'name': o['name'], 'slot': o['slot'], 'kits': o['kits'],
                'explorer': G.OUTFIT_LINKS.get(o['id'])} for o in D.OUTFITS]
    slots = sorted({g['slot'] for g in out if g.get('slot')})
    return {'feature': FEATURE, 'garments': out, 'outfits': outfits, 'states': STATES, 'categories': list(CATEGORIES),
            'slots': {s: equip.SLOT_NAME.get(int(s, 16)) for s in slots},
            'explorer': {'item': EXPLORER_ITEM, 'outfit': EXPLORER_OUTFIT.replace('%s', '{who}').replace('%d', '{n}'),
                         'look': EXPLORER_LOOK},
            'pictures': pictures(),
            'sources': {'names': 'NotHGM/gta6-hash-database (MIT): the game’s 3D model file names the search tries',
                        'links': 'GTA VI Explorer (six.mics.dev): links to its model pages and its 3D outfit customizer, and '
                                 'the paths of its pictures (garment3d, read %s). No licence covers its pictures or 3D models: '
                                 'none is bundled, and the browser loads a picture from the site only when the person turns '
                                 'pictures on' % G3.SOURCE['fetched']}}


def info(h):
    """One garment as build() lists it, or None (h: int or hex)."""
    hx = '%08x' % (h if isinstance(h, int) else equip.parse_hash(h))
    return next((g for g in build()['garments'] if g['id'] == hx), None)
