# Aviary

A collection of small, yet powerful desktop apps for Windows and Apple Silicon Macs.

| App | Purpose |
| --- | --- |
| [Kestrel](apps/kestrel) | Photo Editor |
| [Swift](apps/swift) | Video Editor |
| [Starling](apps/starling) | Digital Audio Workstation |

Downloads are under [Releases](https://github.com/phclark/aviary/releases). 
Each app automatically updates on startup.

- Windows: open the `-setup.exe` file. It installs the app for your account.
- Mac: open the `.dmg` file and drag the app to Applications.
- The zips hold the same apps without an installer.

The files are not signed with a paid certificate, so both systems warn the first time. On Windows, choose **More info**, then **Run anyway**. On a Mac, open **System Settings → Privacy & Security** and choose **Open Anyway**.

## License

The source is here for anyone who wants it, under the [MIT License](LICENSE). Use it however you like. The apps are provided as they are: there is no support, no roadmap and no promise of updates.

Some parts come from others and keep their own licenses:

- The [Manrope](assets/fonts/Manrope-LICENSE.txt) font, under the SIL Open Font License.
- The [icons](assets/icons/LICENSE), from Lucide, under the ISC License.
- The VST3 interfaces in [packages/guests](packages/guests), written after the SDK from Steinberg, under the [MIT License](packages/guests/VST3-LICENSE.txt). VST is a registered trademark of Steinberg Media Technologies GmbH.
- The coding agent skills in `.agents`, except `verify-*`, under the [MIT License](.agents/LICENSE-pstack) of their author.

## Developing

`./nest help` lists the commands to build, test and package every app. [Where things live](docs/layout.md) explains the folders.
