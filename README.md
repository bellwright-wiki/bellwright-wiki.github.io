
# Bellwright Wiki

![GitHub Actions Workflow Status](https://img.shields.io/github/actions/workflow/status/r0ute/bw-wiki/pages.yml)
![GitHub last commit](https://img.shields.io/github/last-commit/r0ute/bw-wiki)

A searchable, automatically generated wiki built from extracted **Bellwright** game data.

## Repository contents

- `assets/` — Extracted game assets, provided as a Git submodule.
- `docs/` — Generated Bellwright wiki documentation and site assets.
- `generator/` — Python package responsible for indexing game data and generating documentation.

Generated documentation covers items, item categories, quests, merchants, animals, characters, resources, equipment, and related game data.

## Generator architecture

The generator follows a two-phase architecture:

1. **Indexing** discovers and parses game data, prepares domain-specific caches, and registers entities.
2. **Rendering** consumes indexed results and shared services to generate Markdown documentation.

All indexers complete before rendering begins. This ensures that renderers have access to a complete entity registry, allowing cross-domain references to resolve consistently without depending on indexer execution order.

### Data flow

```mermaid
flowchart TD
    Assets["Extracted game assets"]

    subgraph Indexing["Phase 1 — Indexing"]
        Indexers["Domain indexers"]
        Caches["Domain-specific caches"]
        Results["Indexed results"]
    end

    subgraph Shared["Shared services"]
        Registry["Entity registry"]
        Icons["Icon cache"]
    end

    subgraph Rendering["Phase 2 — Rendering"]
        Renderers["Domain renderers"]
        Markdown["Markdown documentation"]
    end

    Output["docs/ — Generated documentation and assets"]

    Assets -->|"Discover and parse source data"| Indexers
    Indexers -->|"Load and cache domain data"| Caches
    Caches -->|"Build renderer-ready models"| Results
    Indexers -->|"Register entity identifiers and metadata"| Registry

    Results -->|"Provide domain-specific indexed data"| Renderers
    Registry -->|"Provide canonical names and destinations for reference resolution"| Renderers
    Icons -->|"Resolve and stage icon assets"| Renderers

    Renderers -->|"Generate documentation content"| Markdown
    Markdown -->|"Write generated pages"| Output
    Icons -->|"Copy referenced icon files"| Output
```

The diagram distinguishes the primary domain data from shared rendering services:

- **Indexed results** provide the domain-specific models and data required to generate documentation.
- **Entity registry** provides canonical entity names and output destinations for resolving references across domains. It is available to renderers, although individual renderers may use it differently.
- **Icon cache** provides shared icon lookup and file-copying functionality.

### Responsibilities

| Component | Responsibility |
|---|---|
| `generator/main.py` | Coordinates the indexing and rendering lifecycle. |
| `generator/entity.py` | Defines the shared entity model and registry used for canonical names and destinations. |
| `generator/model/` | Defines renderer-facing immutable data contracts shared across indexing and rendering. |
| `generator/cache/` | Provides shared JSON, icon, and domain-specific caching services. |
| `generator/indexer/` | Discovers and parses domain assets, prepares indexed results, and registers entities. |
| `generator/renderer/` | Generates Markdown documentation from indexed results and shared services. |
| `generator/renderer/common.py` | Provides shared documentation helpers, including page front matter, the documentation index, and navigation. |
| `generator/asset_reference.py` and `generator/slug.py` | Provide pure shared helpers for asset-reference normalization and output-path slug generation. |

Every concrete model implementation in `generator/model/` must be a frozen dataclass, declared with `@dataclass(frozen=True)`. This prevents model fields from being reassigned after construction and keeps renderer-facing data contracts stable across the indexing and rendering phases. Protocols and abstract interfaces define contracts but are not concrete model implementations.

### Indexing

Each domain indexer is responsible for discovering and parsing its domain's assets and preparing the data required by its renderer.

Domain cache instances remain private to their indexer. Returned index results contain renderer-ready models and data, not live domain caches. References that require data from another asset are resolved during indexing and exposed as immutable indexed records.

Indexers also register entities in the shared registry. Asset paths serve as canonical identifiers, allowing entities to be referenced consistently across domains.

The item indexer provides authoritative item names and output destinations. Other indexers may register fallback information when encountering item references, but cannot override authoritative records.

### Rendering

Renderers consume the completed results produced by their corresponding indexers. Shared renderer-facing data contracts live in `generator/model/`; renderers must not import concrete indexer implementations.

The shared entity registry is made available to renderers and provides canonical names and destinations for cross-domain references. Renderers can use it to generate consistent names and links from indexed asset identifiers. Registry usage may vary between domain renderers as their documentation requirements differ.

Relative links are calculated from the generated page location, supporting documentation pages at different directory depths.

Renderers are responsible for generating Markdown, not discovering domain assets. They do not receive live domain cache instances or load domain JSON files.

### Shared services

- **Entity registry:** Maintains canonical entity information and resolves cross-domain references.
- **JSON caches:** Avoid repeatedly loading and decoding the same extracted data.
- **Icon cache:** Deduplicates icon lookups and defers file copying.
- **Documentation helpers:** Provide shared formatting and navigation functionality.

Documentation generation is completed before site assets are copied. This keeps filesystem operations toward the end of the generation process and helps detect content-generation failures before unnecessary asset writes.

## Running the generator

Run from the repository root:

```bash
python -m generator
```

The generator reads extracted game data from `assets/` and writes generated Markdown and site assets under `docs/`.

The GitHub Pages workflow runs the generator before building the Jekyll site and checks Python formatting with Ruff.

## Testing

The test suite is organized into two main categories:

- **Unit tests** (`unit`) verify isolated functions and components independently of the real game assets. They use synthetic data and temporary filesystem fixtures to cover behavior, edge cases, and data transformations.
- **Integration tests** (`integration`) exercise multiple components together using the extracted game assets. They cover cross-domain indexing, asset integrity, and complete documentation generation.

Additional markers identify tests with specific execution requirements:

- `assets` identifies tests that require the extracted game asset submodule.
- `slow` identifies comparatively expensive tests, such as complete documentation generation.

These markers can be combined with the main test categories.

Run all tests from the repository root:

```bash
pytest
```

Run only unit tests:

```bash
pytest -m unit
```

Run all tests except unit tests:

```bash
pytest -m "not unit"
```

The test suite runs on every push to every branch. CI executes unit tests first, followed by all remaining tests, including integration tests.

Integration tests validate actual game data rather than relying on synthetic datasets. Synthetic data is reserved for isolated unit-test scenarios and edge cases that do not require real game exports.

The full-generation integration tests also verify generated documentation structure, internal Markdown links, and deterministic output across consecutive runs.

## Deployment

| Environment | Branch |
|---|---|
| [Stage](https://r0ute.github.io/bw-wiki/) | Any branch except `master` |
| [Production](https://bellwright-wiki.github.io/) | `master` |
