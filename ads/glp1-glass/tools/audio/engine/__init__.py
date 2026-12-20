"""MyFastRx audio engine: songs as Python data, rendered with Surge XT (VST3 via pedalboard), a Python SFZ sampler
over CC0 multisample libraries, pedalboard + Dragonfly FX, numpy mixing/sidechain, loudness mastering and QC."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))          # ads/glp1-glass
TOOLS = os.environ.get('AUDIO_TOOLS', os.path.join(ROOT, 'audio', '_tools'))
LIBS = os.environ.get('AUDIO_LIBS', os.path.join(ROOT, 'audio', '_libs'))
SR = 48000
