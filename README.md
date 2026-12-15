bash -lc cat > /mnt/data/README.md <<'EOF'
# GrainLens

**Computer vision for particle-size distribution estimation from photographs of unconsolidated sandy soils**

Research software developed at the **Helmut-Schmidt-Universität / Universität der Bundeswehr Hamburg**.

**Developer:** Jorge Enrique Caballero Castillo  
**Supervisor:** Univ.-Prof. Dr.-Ing. habil. Sascha Henke  
**Status:** Research and active development (December 2026)  
**License:** MIT (see `LICENSE`)

> **Documentation scope.** This README describes the research design, intended data flow, and implementation decisions discussed through 15 December 2026. It is not a source-code audit. Exact commands, dependencies, routes, database columns, and model implementations must be checked against the current repository before a release. No experimental accuracy claims are made here.

## 1. Overview

GrainLens investigates whether convolutional neural networks (CNNs) can reliably estimate the **particle-size distribution (PSD)** of unconsolidated sandy soil from ordinary photographs under controlled acquisition conditions.

The research question is whether useful PSD information can be recovered from visible grain arrangements, not whether deep learning is necessarily preferable to conventional laboratory methods. Laboratory characterization provides reference measurements and an opportunity to quantify variability.

The application combines:

- Experimental-mixture and photograph registration.
- Image annotation and CamSizer measurement association.
- Image preparation, tiling, augmentation, and TFRecord generation.
- CNN model training and experiment tracking.
- Image-based PSD inference and result visualization.
- Database-backed provenance from physical mixture to prediction.

## 2. Experimental design

### 2.1 Prepared mixtures

The controlled study comprises **126 designed sand mixtures**, using nominal fractions of **63, 125, 250, 400, 500, and 1000 µm**. Anchor fractions were varied in increments of 5 percentage points. Each prepared mixture is approximately 5 kg and is placed in a 40 × 40 cm container.

These values describe the experimental design; they do not imply that all mixtures have been photographed, characterized, or entered into the database.

### 2.2 Photographic acquisition

The imaging setup is designed to reduce avoidable variation in acquisition conditions. The camera discussed for the project is a **Fujifilm GFX 100 II**, operated with **FUJIFILM Tether App**. The Python application does not directly control this tethering software.

A physical mixture may be photographed repeatedly, including after remixing, so that different visible surface arrangements share the same nominal bulk PSD. This is intentional: a model should learn information associated with PSD rather than memorize one particular grain arrangement.

### 2.3 CamSizer characterization

For a prepared mixture, four surface subsamples may be taken after homogenization and characterized with CamSizer. Material is returned to the prepared sample afterward. The trailing number in a measurement filename distinguishes replicate measurements, **not** separate physical mixtures.

Replicate measurements can be used to characterize sampling/surface variability, for example through descriptive statistics such as standard deviation. The exact measurement import format, aggregation rule, and treatment of uncertainty must be confirmed in the current code and analysis protocol.

## 3. Scientific and methodological principles

1. **Predict a PSD vector:** the principal direct-regression target is a vector of normalized fraction proportions, with predictions expressed as percentages for users.
2. **Keep physical mixtures together in data splits:** photographs, tiles, and augmentations originating from the same `PreparedSample` must not leak across training, validation, and test sets.
3. **Distinguish labels from measurements:** designed mixture proportions and measured CamSizer distributions serve different evidential roles and should not be silently conflated.
4. **Track provenance:** preserve links among physical mixtures, photographs, transformations, TFRecords, and experiments.
5. **Match preprocessing:** training and inference must apply the same architecture-appropriate image transformations.
6. **Preserve original records:** historical TFRecords should remain available for audit, with their version and pixel-value convention documented.
7. **Avoid unsupported derived metrics:** nominal fraction labels alone are insufficient to construct a verified sieve-passing curve or derive D10, D30, D50, D60, Cu, or Cc.

## 4. Application architecture

GrainLens is a Python-based application with a **FastAPI** backend, **SQLite** persistence, and browser-based HTML/JavaScript interfaces. Development has been carried out in a Windows/WSL2 environment.

Conceptual flow:

1. Register or select a project/dataset.
2. Register a physical prepared mixture and its nominal fractions.
3. Associate one or more photographs with that mixture.
4. Associate replicate CamSizer measurements where available.
5. Generate derived image samples and reproducible training records.
6. Split data by physical mixture and train CNN experiments.
7. Load a recorded model version and predict PSD from a new image.

The repository's actual module boundaries and database schema are authoritative; the workflow above is a design description, not a guarantee that every step is currently implemented end to end.

## 5. Data model and traceability

### 5.1 Core identities

- **Dataset / project:** logical collection of experimental data. `DatasetID` is generated by the database and retained internally, rather than typed manually.
- **PreparedSample:** one physical prepared mixture, identified by a database-generated `PreparedSampleID`.
- **Sample:** a photograph of a prepared mixture, distinct from the physical mixture itself; it has its own `SampleID`.
- **Derived image / tile / augmentation:** a processed observation derived from a photograph, with transformations and random seeds recorded.
- **Training record / TFRecord:** serialized data derived from registered samples, retaining a traceable version and processing convention.
- **Model experiment/version:** model configuration, dataset provenance, initialization, preprocessing, training settings, and outputs.

One prepared mixture can have multiple photographs; one photograph can yield multiple tiles or augmentations. All derived observations retain the parent mixture identity for grouped splitting.

### 5.2 Database conventions

Database IDs should be generated internally. Users select a project and identify mixtures using meaningful labels, rather than manually entering database primary keys. The intended implementation uses direct parameterized SQL operations through `Database`, rather than legacy per-entity wrapper functions that were removed during refactoring.

**Do not introduce new database tables solely from this README.** The existing schema is to be preserved unless a separate schema change is explicitly agreed.

### 5.3 Minimum provenance to preserve

For each processed observation or experiment, retain where supported by the schema:

- Dataset, `PreparedSampleID`, and `SampleID`.
- Source image identity and image acquisition metadata.
- Image dimensions, color convention, and preprocessing version.
- Tiling/cropping parameters and augmentation description.
- Random seed(s) and dataset split assignment.
- TFRecord path/version and numeric pixel range.
- Model architecture, weights initialization, and model version.
- Training configuration and evaluation outputs.

Where the current schema does not store one of these fields, treat it as a traceability requirement to verify, not an already-implemented column.

## 6. Image annotation

The browser annotation workflow is intended to let a user:

- Select a project and a labeled physical mixture.
- Open a local folder of JPEG photographs.
- Browse photographs, inspect metadata, and associate them with the mixture.
- Enter or review nominal PSD fractions.
- Associate CamSizer measurement files.

The folder-selection approach agreed for university-network HTTP access uses an HTML file input with `webkitdirectory` rather than `window.showDirectoryPicker()`. It is intended to select JPEG files in the chosen folder, alphabetically, without automatically uploading them merely because the folder was selected. Verify the current `annotation.html` before relying on this behavior.

## 7. CamSizer files

CamSizer measurements are associated with the physical prepared mixture and must not be mistaken for independent mixtures because their filenames differ by a replicate counter.

The actual file reader, accepted extensions, worksheet/column parsing, and API integration **have not been verified for this README**. In particular, do not assume a file is imported merely because its extension appears in a browser file picker.

## 8. Image preprocessing and TFRecords

### 8.1 Current agreed conventions

- **New TFRecords:** RGB `float32` image values in **[0, 1]**.
- **PSD labels:** percentages as stored targets; normalize to proportions as appropriate at the model-training boundary.
- **Historical TFRecords:** preserve unchanged, and document their preprocessing version and original numeric range.
- **Architecture-specific preprocessing:** apply consistently in training and inference, outside the general-purpose TFRecord writer when appropriate.
- **Reproducibility:** record augmentation and sampling seeds and transformation parameters.

The agreed direction is to keep architecture-specific preprocessing aligned between `trainModel.py` and `prediction.py`, without silently rewriting archived records.

### 8.2 Leakage prevention

Create train/validation/test partitions **at the physical mixture level**, before generating or assigning derivative samples to partitions. All photographs, tiles, and augmentations of one `PreparedSampleID` belong to the same partition. Record the split seed and membership for reproducibility.

## 9. CNN training

The project investigates multiple CNN approaches for direct PSD estimation. Model comparison must account for differences in:

- Random versus ImageNet-pretrained initialization.
- Input image preprocessing and image resolution.
- Feature aggregation and prediction heads.
- Output activation, scale, and normalization.
- Training data, split membership, and augmentation.

For direct PSD regression, the agreed approach is to predict normalized fractions with a **softmax** output, then convert them to percentages for presentation. Random and pretrained initialization should be configurable where supported. Each architecture's established feature-aggregation design should be retained rather than changed solely to make architectures look uniform.

**U-Net caveat:** a segmentation-style U-Net outputs pixel maps, not directly a six-component PSD vector. Its use for direct PSD prediction requires a separately specified head or aggregation mechanism and is outside the currently settled direct-regression scope.

### 9.1 Recommended evaluation

Report metrics on a held-out **mixture-grouped test set**, including per-fraction errors and a distribution-level metric. Compare against simple baselines, report variability across random seeds or repeated runs where feasible, and evaluate sensitivity to different surface arrangements. Any published performance figures must come from actual experiment logs, not from this README.

## 10. PSD prediction

The prediction interface is designed to allow users to select a trained model and version, choose a JPEG image, and display predicted fraction percentages together with model metadata.

Predicted percentages should be interpreted as **estimated composition for the model's defined fraction bins**, not automatically as a certified sieve-analysis result.

A cumulative sum over nominal fraction labels is not necessarily a physically valid **percent passing** curve. Until interval boundaries and conventions are verified, do not calculate or label D10, D30, D50, D60, Cu, or Cc as validated geotechnical parameters.

## 11. Repository components

The following filenames have been discussed during development. Their current existence, exact capitalization, imports, and public APIs must be checked in the checked-out repository:

| Component | Intended responsibility |
| --- | --- |
| `main.py` | FastAPI application, routes, and integration |
| `Database.py` / database module | SQLite operations and data persistence |
| `dataBaseFill.py` | Database initialization/reference-data workflow |
| `TFRecorder.py` | TFRecord creation and record provenance |
| `trainModel.py` | CNN training and experiment configuration |
| `prediction.py` | Model loading and PSD inference |
| `camsizer_routes.py` | CamSizer-related API integration, if present |
| `annotation.html` | Photograph and mixture annotation UI |
| `index.html` | Application landing page |
| `training.html` | Model training UI |
| `prediction.html` | Prediction UI |

Older socket-based camera positioning/control classes and redundant database wrapper functions were removed during refactoring. Do not reintroduce them without a new requirement.

## 12. Installation and running

### 12.1 Prerequisites

- Windows with WSL2, or a compatible Linux environment.
- Python and a virtual environment.
- Dependencies specified by the repository's actual requirements or project configuration.
- Appropriate filesystem permissions for photographs, CamSizer files, model outputs, and SQLite storage.
- A compatible browser, such as Microsoft Edge or Chrome, for the directory-selection interface.

### 12.2 Setup template

From the checked-out repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
