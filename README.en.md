# Hermes PLAUD → Obsidian

> 🇰🇷 한국어: [README.md](README.md)

A Hermes plugin that imports PLAUD Transcripts, Summaries and Highlights into Obsidian as source-preserving Markdown (manual runs, no automatic schedule). Each platform has its own folder. Every folder must install on its own, so the folders do not share code and are maintained separately.

| Platform | Folder | Install path | Status |
|---|---|---|---|
| Windows | [`windows/`](windows/README.en.md) | `gary3207/00.PLAUD/windows/source` | Verified in operation (v1.0.1) |
| macOS | [`mac/`](mac/README.en.md) | `gary3207/00.PLAUD/mac/source` | Offline and isolated-install checks passed; source Import not yet verified on a live account ([verification record](mac/VERIFICATION.en.md)). The local model processing path runs on a live account |

The Kanban connector plugin lives in each folder's `source/kanban` and is installed separately. The Mac folder also has a [local processing](mac/README.en.md#local-processing-transcribe-and-summarize-with-local-models-mac-only-optional) path that transcribes, diarizes and summarizes recording audio with local models.

## Layout change

The Windows code used to sit in the repository root `source/`. It is now in `windows/source/`. Install commands that used the old `.../00.PLAUD/source` path must switch to the new path; installs pinned to an older commit SHA with `--ref` keep working.

## License

MIT ([LICENSE](LICENSE))
