"""Instrument registry: every entry was checked here (key map read, sounding pitch measured with YIN; see
tools/audio/calibrate.py and audition_surge.py). Write notes at SOUNDING pitch; `transpose` compensates."""
from .mix import Inst

UNRULY = 'unruly-drums/Programs/01-kit-sticks.sfz'          # Karoryfer Unruly Drums (CC0), multi-mic
RUSTY = 'big-rusty-drums/Programs/02-basic.sfz'             # Karoryfer Big Rusty Drums (CC0)
HATPHAT = 'hat-with-the-phat/Programs/02-basic.sfz'         # Karoryfer The Hat With The Phat (CC0)
FRANKEN = 'frankensnare/Programs/01-frankensnare.sfz'       # Karoryfer Frankensnare (CC0)
VCSL = 'vcsl/Idiophones/Struck Idiophones/'                 # Versilian VCSL (CC0)
VSCO = 'vsco2ce/'                                            # Versilian VSCO 2 CE (CC0)

# General-MIDI-style keys in the Karoryfer kits
KICK, SIDESTICK, SNARE, SNARE_EDGE, RIM, HAT_CL, HAT_PEDAL, HAT_OPEN, CRASH, RIDE = 36, 37, 38, 39, 40, 42, 44, 46, 49, 51
TOM_LO, TOM_MID = 41, 45

def kit(path=UNRULY, seed=1, **kw): return Inst('sfz', path, {'seed': seed, **kw})
def claps(seed=2): return Inst('sfz', VCSL + 'Claps.sfz', {'seed': seed})                 # keys 60 (group clap), 61 (solo)
def shaker_small(seed=3): return Inst('sfz', VCSL + 'Shaker, Small.sfz', {'seed': seed})  # keys 60-67 articulations
def shaker_large(seed=4): return Inst('sfz', VCSL + 'Shaker, Large.sfz', {'seed': seed})  # 60 hit, 61/62 shakes
def tambourine(seed=5): return Inst('sfz', VCSL + 'Tambourine 1.sfz', {'seed': seed})     # 60 hit, 61 roll, 62 shake
def triangle(seed=6): return Inst('sfz', VCSL + 'Triangles.sfz', {'seed': seed})
def mark_tree(): return Inst('sfz', VCSL + 'Mark Trees.sfz', {})                          # 60 asc ... 65

def bass_finger(seed=7): return Inst('sfz', 'big-little-bass/Programs/02-big_little_soft_pluck.sfz', {'seed': seed, 'transpose': 12})
def bass_pick(seed=7): return Inst('sfz', 'big-little-bass/Programs/01-big_little_pluck.sfz', {'seed': seed, 'transpose': 12})
def bass_darkblack(seed=7): return Inst('sfz', 'black-and-blue-basses/Programs/06-darkblack_pluck_warm.sfz', {'seed': seed, 'transpose': 12})
def bass_babyblue(seed=7): return Inst('sfz', 'black-and-blue-basses/Programs/04-babyblue_warm.sfz', {'seed': seed, 'transpose': 12})

def gtr_clean(seed=8): return Inst('sfz', 'shinyguitar/Shinyguitar/Programs/main.sfz', {'seed': seed})   # E2..
def gtr_muted(seed=8): return Inst('sfz', 'black-and-green-guitars/Programs/05-green_staccato.sfz', {'seed': seed})
def gtr_twang(seed=8): return Inst('sfz', 'black-and-green-guitars/Programs/04-green_twang.sfz', {'seed': seed})

def piano_osiris(seed=9): return Inst('sfz', 'osiris-piano/Osiris Piano/Programs/02-warm.sfz', {'seed': seed})
def piano_upright(seed=9): return Inst('sfz', 'upright-piano-kw/UprightPianoKW-SFZ+FLAC-20220221/UprightPianoKW-20220221.sfz', {'seed': seed})

def brass(kind='TrumpetStac'): return Inst('sfz', VSCO + kind + '.sfz', {})              # TrumpetStac, FHornStac, TromboneStac
def strings(kind='ViolinEnsSpic'): return Inst('sfz', VSCO + kind + '.sfz', {})
def glock(): return Inst('sfz', VSCO + 'Glockenspiel.sfz', {})

# Surge XT factory patches; transpose = measured sounding-octave compensation
SURGE_T = {'Plucks/Nice Pluck 1': 0, 'Plucks/Nice Pluck 2': 0, 'Plucks/Nice Pluck 3': 0, 'Plucks/Nice Pluck 4': 12,
           'Plucks/Nice Pluck 5': 12, 'Plucks/Friendly': 12, 'Plucks/Light 2': 0, 'Plucks/Clean': 0, 'Plucks/Woody': 0,
           'Plucks/Magic Music Box': -12, 'Plucks/Saw Pluck': 0, 'Keys/EP 1': 0, 'Keys/EP 2': 0, 'Keys/DX EP': 0,
           'Keys/Soft Suitcase': 0, 'Polysynths/Anthemish 3': 0, 'Polysynths/Uni Saw FB': 0, 'Polysynths/Smooth Stabs': 0,
           'Polysynths/Super Jupiter': 12, 'Polysynths/Oberheim Dreams': 12, 'Polysynths/Anthemish 1': 12,
           'Polysynths/Uni 1': 12, 'Basses/Sub 1': 12, 'Basses/Sub 2': 12, 'Basses/Rubber Bass': 12, 'Basses/Smoothie': 12,
           'Basses/Square Bass': 12, 'Basses/FM Bass 1': 24, 'Basses/Deep End': 24, 'Pads/Bright': 0, 'Pads/Sawteeth': 0,
           'Pads/MKS-70 Warm Pad': 12, 'Pads/Sunday': 0, 'Pads/Pad 1': 0, 'Leads/Butter': 0, 'Leads/Sine Lead': 0,
           'Brass/Synth Brass 1': 0, 'Brass/OB-8 Jump': 12,
           'Polysynths/Poly Ahhs': 0, 'Pads/Ooh': 0, 'Basses/Distorted FM': 12, 'Basses/Dist Bass 1': 24, 'Basses/Attacky': 24}

def surge(patch, **params):
    return Inst('surge', patch, {'transpose': SURGE_T.get(patch, 0), 'params': params or None})
def brush_kit(seed=1): return Inst('sfz', 'unruly-drums/Programs/02-kit-brushes.sfz', {'seed': seed})
def vibes(seed=31): return Inst('sfz', VCSL + 'Vibraphone - Soft Mallets.sfz', {'seed': seed})
def marimba(seed=32): return Inst('sfz', VCSL + 'Marimba.sfz', {'seed': seed})
def sleigh(seed=33): return Inst('sfz', VCSL + 'Sleigh Bells.sfz', {'seed': seed})
# brightness check (C5, vel 90; dB of 0.8-1.6k / 1.6-3.2k / 3.2-6.4k vs 0.4-0.8k): Upright KW -17/-26/-34,
# Osiris natural -23/-46/-57, VCSL Steinway B -7/-19/-25, VCSL Yamaha upright -1/-10/-30
def piano_yamaha(seed=9): return Inst('sfz', 'vcsl/Chordophones/Zithers/Upright Piano, Yamaha.sfz', {'seed': seed})
def piano_steinway(seed=9): return Inst('sfz', 'vcsl/Chordophones/Zithers/Grand Piano, Steinway B.sfz', {'seed': seed})
