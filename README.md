# Aviary

Three small desktop apps for Windows and Apple Silicon Macs.

| App | What it does | Written in |
| --- | --- | --- |
| [Kestrel](apps/kestrel) | Edits photos | Blood |
| Swift | Edits video. It is being moved here | Blood |
| [Starling](apps/starling) | Records and arranges music | Python, with a Blood version to come |

Downloads are under [Releases](https://github.com/phclark/aviary/releases). Each app looks for a newer release by itself.

## License

The source is here for anyone who wants it, under the [MIT License](LICENSE). Use it however you like. The apps are provided as they are: there is no support, no roadmap and no promise of updates.

Some parts come from others and keep their own licenses:

- The [Manrope](assets/fonts/Manrope-LICENSE.txt) font, under the SIL Open Font License.
- The [icons](assets/icons/LICENSE), from Lucide, under the ISC License.
- The coding agent skills in `.agents`, except `verify-*`, under the [MIT License](.agents/LICENSE-pstack) of their author.
- The packaged Starling includes GPLv3 components, so that download as a whole is under the [GPLv3](apps/starling/licenses). Its own source stays MIT.

## Work on it

`./nest help` lists the commands to build, test and package every app. [Where things live](docs/layout.md) explains the folders.
