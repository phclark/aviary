Starling is a music editor from https://github.com/phclark/aviary

The packaged Starling is covered by the GNU General Public License, version 3,
because it contains the pedalboard library. Its text is in GPL-3.0.txt.
Starling's own source code is under the MIT License, in MIT.txt.
There is no warranty.

Source code
  Starling, for each release      https://github.com/phclark/aviary/releases
  pedalboard, with JUCE and VST3  https://github.com/spotify/pedalboard
  libsndfile                      https://github.com/libsndfile/libsndfile
  mpg123 and LAME                 https://mpg123.org and https://lame.sourceforge.io
  wxPython and wxWidgets          https://github.com/wxWidgets/Phoenix

starling/requirements.txt in the source of each release names the exact version
of every library. The build guide there recreates this package.

What is inside
  pedalboard       GPLv3. Contains JUCE (GPLv3) and the VST3 SDK (GPLv3)
  libsndfile       LGPL 2.1. A separate library file that you may replace.
                   Contains FLAC, Ogg, Vorbis and Opus (BSD), mpg123 (LGPL 2.1)
                   and LAME (LGPL 2)
  wxPython         wxWindows Library Licence
  PortAudio        MIT, used through sounddevice
  RtMidi           MIT, used through python-rtmidi
  Python           Python Software Foundation License
  Manrope          SIL Open Font License
  Lucide icons     ISC

The other files and folders here hold the full license text of each component.

VST is a trademark of Steinberg Media Technologies GmbH.
