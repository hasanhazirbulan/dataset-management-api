# Architecture

```mermaid
flowchart TD
    Client --> Router["FastAPI router"]
    Router --> Schema["Pydantic contracts"]
    Router --> Service["Dataset service"]
    Service --> Metadata["SQLite repository"]
    Service --> Files["CSV repository"]
    Service --> Algorithms["Dataset algorithms"]
    Algorithms --> Files
```

```mermaid
erDiagram
    DATASET ||--|| CSV_OBJECT : identifies
    DATASET {
        text id PK
        text filename
        integer size_bytes
        integer row_count
        integer column_count
        text created_at
    }
    CSV_OBJECT {
        text dataset_id PK
        bytes content
    }
```

CSV_OBJECT is conceptual. Its key is the UUID in the filename and it lives on disk. SQLite has one physical table. The service owns consistency across the two stores.

The application factory configures repositories and creates the service during lifespan startup. The router resolves it through `Depends`. A test can configure a fresh storage directory and exercise HTTP, file I/O, SQLite, and the actual algorithms together.
