"""Video 1 soft foley stem from v1_sfx_cues.json: recorded CC0 sounds (engine/foley.py), each set to a level relative
to the VO's speech loudness (18-24 dB under), placed by its transient (ticks/taps) or energy peak (swishes)."""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from engine import SR, fx, foley as FO

CUES = os.path.join(os.path.dirname(__file__), 'v1_sfx_cues.json')
ROLES = {'card_tick': FO.v1_card_tick, 'fabric_swish': FO.v1_fabric_swish, 'check_tap': FO.v1_check_tap,
         'phone_tap': lambda k: FO.v1_phone_tap(), 'air_swell': lambda k: FO.v1_air_swell()}

def active_rms_db(a):
    m = fx.st(a).mean(0); e = np.sqrt(np.convolve(m ** 2, np.ones(480) / 480, 'same'))
    act = e > e.max() * 10 ** (-20 / 20)
    return 20 * np.log10(np.sqrt(np.mean(m[act] ** 2)) + 1e-9)

def render(n, vo_speech_lufs, cues_path=CUES):
    cues = json.load(open(cues_path))['cues']; out = np.zeros((2, n), np.float32); rep = []; count = {}
    for c in cues:
        k = count.get(c['role'], 0); count[c['role']] = k + 1
        a, sy = ROLES[c['role']](k)
        if c['sync'] == 'peak_before_land': at = c['at'] - 0.08      # the swish peaks just before the card lands
        else: at = c['at']
        g = (vo_speech_lufs + c['level_db']) - active_rms_db(a)
        a = a * fx.db(g); i = int((at - sy) * SR); j = min(n, i + a.shape[1])
        out[:, max(0, i):j] += a[:, max(0, -i):j - i]
        rep.append({'id': c['id'], 'role': c['role'], 'at': at, 'target_db_under_vo': -c['level_db']})
    return out, rep
