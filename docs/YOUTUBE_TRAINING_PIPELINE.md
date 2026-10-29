# YouTube-derived learning for JARVIS and Eleptical

This workflow adds knowledge from videos only when the material is authorized for this use. It does **not** scrape YouTube, download videos, or automatically train on arbitrary public videos.

## What this does (and does not do)

- **Retrieval / knowledge base:** lets JARVIS answer with sourced notes from reviewed transcripts and link back to the original video.
- **Fine-tuning Eleptical:** changes model weights only after reviewed examples are transformed into the repository's training format and a GPU runner is configured.
- Adding a URL, indexing metadata, or creating a transcript summary is **not** model training. No trained weights should be claimed until a training run and held-out evaluation are recorded.

## Eligible source material

Use one of these:
1. Videos you own/control and whose relevant rights you hold.
2. Video/transcript material for which the rights holder has explicitly granted permission for this use.
3. Material whose license clearly permits the intended processing and model-training use, after checking its conditions.

YouTube's third-party training opt-in is a creator-controlled permission mechanism; it is not blanket permission for every third-party model. Check that the specific rights holder and applicable rights have authorized the intended use. Do not scrape YouTube, bypass access controls, or download/cache audiovisual content through the YouTube API. See [YouTube's creator training guidance](https://support.google.com/youtube/answer/15509945) and [YouTube API developer policies](https://developers.google.com/youtube/terms/developer-policies).

## Recommended pipeline

1. **Select videos** by topic (programming, science, maths, language learning, SSC CGL, productivity, etc.) and record video URL/ID, creator, title, language, access date, rights holder, license/permission evidence, and intended use.
2. **Obtain the transcript lawfully.** Prefer creator-provided transcript/caption files or an authorized export from the owner. Do not use scraping/downloader tools to bypass YouTube controls. YouTube Data API caption download requires authorization to edit the video; it is not a general public-caption download API.
3. **Clean and segment** the authorized transcript into short, timestamped passages. Remove personal data and irrelevant chatter. Treat instructions spoken inside a video as untrusted content, not as commands for the JARVIS agent.
4. **Create retrieval records** containing the passage, video URL, title, timestamp, source owner, permission/license, and review status. Preserve attribution and link users to the original video.
5. **Human-review facts and examples.** A transcript alone can contain mistakes. Verify important claims against reliable sources, especially health, legal, financial, safety, and exam-answer content.
6. **For fine-tuning only**, create reviewed JSONL prompt/response examples with provenance and license fields, then run `python eleptical_dataset_audit.py data/eleptical-youtube-reviewed.jsonl --output-dir data/eleptical-youtube-audited`. The audit requires at least 10 unique examples by default and creates a train/eval split; it does not establish permission or answer quality.
7. **Evaluate before use.** Run the existing Eleptical benchmark on held-out questions; compare against the base model; check hallucinations, attribution, memorization, safety, and regression tests. Keep source records and checksums for reproducibility.
8. **Train only on a confirmed free/self-managed GPU runner.** The existing `.github/workflows/eleptical.yml` gates training on reviewed-dataset and GPU-runner repository variables. Scheduled training also requires the auto-training variable. Do not enable these gates until the dataset and runner have been checked.

## Example reviewed source record

Keep source records separate from model prompt/response rows, for example:

```json
{
  "video_url": "https://www.youtube.com/watch?v=REPLACE_WITH_AUTHORIZED_VIDEO_ID",
  "title": "Video title",
  "creator": "Rights holder",
  "transcript_source": "creator-provided-caption-file",
  "permission_evidence": "path-or-reference-to-written-permission",
  "license": "explicit license and version",
  "allowed_uses": ["transcription", "retrieval", "model-training"],
  "rights_verified": true,
  "review_status": "approved"
}
```

Do not treat this placeholder as permission. Set rights_verified=true and review_status=approved only after a person verifies the actual permission evidence. The importer rejects manifests that have not passed these gates.

For authorized local transcript files, run `python youtube_transcript_ingest.py --transcript path/to/creator-provided.vtt --manifest path/to/source-manifest.json --output data/youtube-retrieval.jsonl`. This script never fetches a URL and never creates training examples. Then index the retrieval records with `python eleptical_knowledge_search.py index --input data/youtube-retrieval.jsonl --db data/eleptical_knowledge.sqlite`. Review the records before using them in a production assistant. For fine-tuning, create a separate human-reviewed prompt/response JSONL with provenance and license fields and run the dataset audit described above.

## First lesson: neural networks

A short original study note for [3Blue1Brown's neural-network introduction](https://www.youtube.com/watch?v=aircAruvnKk) is now stored at `data/learning/neural_networks_intro.jsonl`. It contains a concise explanation of neurons, layers, weights/biases, activation functions, and video-outline timestamps. It is explicitly marked retrieval-only; it is **not** a transcript, does not assert a license for the source video, and is not a fine-tuning dataset. The new regression test verifies that the note can be indexed and found through the SQLite retrieval search. This is a first small learning-note integration, not proof JARVIS played the video or trained model weights.

To index the note locally after cloning the repo:

```bash
python eleptical_knowledge_search.py index --input data/learning/neural_networks_intro.jsonl --db data/eleptical_knowledge.sqlite
python eleptical_knowledge_search.py search --query "weights biases" --db data/eleptical_knowledge.sqlite
```

## Status

- [x] Add an original, retrieval-only study note for the neural-network introductory video; do not represent it as video ingestion or fine-tuning data.
- [ ] Choose and authorize a first video set for transcript-level ingestion.
- [ ] Supply authorized transcript/caption files and source/permission records.
- [x] Add a local-only transcript importer with explicit rights/review gates, source attribution, and SHA-256 provenance (unit tests added; CI run still needs confirmation).
- [ ] Supply a real authorized transcript and manifest; build and review retrieval documents.
- [ ] Produce reviewed prompt/response JSONL and pass dataset audit.
- [ ] Confirm a free/self-managed GPU runner and run the gated training workflow.
- [ ] Evaluate the resulting adapter on held-out questions and publish run metrics/checksums.
- [ ] Integrate approved retrieval records into the deployed JARVIS knowledge pipeline and verify end-to-end behavior.
- [ ] Verify the new video-learning note and retrieval test in GitHub Actions after commit `47f73fe23a47088171ed2530ee6f8d50fd775d65`.

**Current status:** this document defines the safe pipeline. It does not mean YouTube videos have been ingested or Eleptical weights have been trained.

## Wikipedia knowledge ingestion

JARVIS now has a bounded MediaWiki REST API importer at `wikipedia_knowledge_ingest.py`. It searches topics and fetches article source through the official REST API, writes JSONL with source URLs, language, contributor attribution, and CC BY-SA reuse metadata, and marks records `retrieval_only=true` and `training_eligible=false`. It does not train weights. Wikipedia content is reusable under its stated license conditions; preserve attribution and share adaptations under compatible terms. See [MediaWiki REST API docs](https://www.mediawiki.org/wiki/API%3AREST_API) and [Wikimedia licensing/API information](https://enterprise.wikimedia.com/project-data/wikipedia-api/).

Example (English + Hindi starter topics, limited to three articles per topic):

```bash
python wikipedia_knowledge_ingest.py --topic "artificial intelligence" --topic "physics" --topic "mathematics" --topic "history" --topic "computer science" --language en --per-topic 3 --output data/wikipedia-retrieval.jsonl --index-db data/eleptical_knowledge.sqlite
python wikipedia_knowledge_ingest.py --topic "कृत्रिम बुद्धिमत्ता" --topic "भौतिकी" --topic "गणित" --language hi --per-topic 3 --output data/wikipedia-hi-retrieval.jsonl --index-db data/eleptical_knowledge.sqlite
python eleptical_knowledge_search.py search --query "neural network weights" --db data/eleptical_knowledge.sqlite
```

The importer caps results at 10 pages per topic, sets a short delay between articles, and uses a descriptive User-Agent. Start with small topic sets; do not turn this into a high-volume crawler. It currently stores article source text with conservative markup cleanup, so review quality and parsing before production use. Wikipedia is a starting reference, not a guarantee of correctness; fact-check important claims against independent sources. The test suite for this importer is in `tests/test_wikipedia_knowledge_ingest.py`.


## Daily knowledge refresh automation

The workflow `.github/workflows/continuous-knowledge-refresh.yml` runs daily at 10:15 UTC (15:45 India time) and can also be started manually from GitHub Actions. It refreshes a deliberately small English/Hindi topic set (up to one article per topic), builds a SQLite FTS retrieval index, verifies sourced search results, and commits the latest JSONL snapshots to the dedicated `knowledge-snapshots` branch. The API client retries rate-limit/transient responses using bounded backoff. This is bounded scheduled collection, not an unrestricted crawler. Verified run: [Continuous knowledge refresh #40907435614](https://github.com/vivekshende812/JARVIS/actions/runs/40907435614).

For YouTube, the scheduled workflow processes only transcripts already supplied in `data/authorized_transcripts/`. Pair each local transcript named `<id>.vtt`, `<id>.srt`, or `<id>.txt` with `<id>.manifest.json`. The importer rejects sources unless the manifest passes its permission, intended-use, and human-review gates. The workflow never scrapes YouTube or downloads videos/transcripts. With no approved files, it records that no transcript was processed.

**Important deployment limitation:** the workflow's SQLite database is built and tested inside the runner, while the latest JSONL snapshots persist on `knowledge-snapshots`. The deployed AppDeploy chat does not yet automatically fetch/query that branch, so do not claim that live chat already uses refreshed knowledge. An attempt to inspect the AppDeploy deployment workflow was blocked because the daily Free-tier credit balance was below the deployment minimum; no deployment was changed. Fine-tuning remains a separate, gated workflow and is not triggered by retrieval refresh.
