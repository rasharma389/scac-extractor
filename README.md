# SCAC Matching Agent

A comprehensive carrier matching system that maps free-form carrier names to master shipping records, returning SCAC codes with multi-validation and confidence scoring. Available as both a Python module and REST API.

## Features

- **Deterministic matching** with clear scoring rules
- **SCAC code extraction** from carrier names
- **Multi-validation system** with confidence scoring
- **Fuzzy matching** with Jaro-Winkler similarity
- **Ambiguity detection** when multiple matches are possible
- **Normalization** of carrier names (removes stopwords, handles synonyms)
- **JSON output** with detailed reasoning and validation data
- **REST API** for integration with any language
- **Batch processing** for multiple carriers
- **Search functionality** by name or SCAC code

## Installation

### Option 1: Python Module (No Dependencies)
```bash
# Core functionality uses only Python standard library
python3 carrier_matcher.py
```

### Option 2: API Server (With Dependencies)
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start API server
python3 scac_api.py
```

## Usage

### 1. Python Module Usage

#### Simple One-Liner
```python
from scac_client import match_scac

# Get SCAC code with validation
result = match_scac("MSC")
print(result["chosen_scac"])  # "MSCU"
print(result["validation"]["confidence"])  # "very_high"
```

#### Advanced Client Usage
```python
from scac_client import SCACClient

client = SCACClient()

# Single match
result = client.match_carrier("HAPAG-LLOYD (THAILAND) LTD.")
print(f"SCAC: {result['chosen_scac']}, Confidence: {result['validation']['confidence']}")

# Batch processing
carriers = ["MSC", "Maersk", "COSCO", "YANG MING"]
batch_result = client.batch_match(carriers)
print(f"Processed {batch_result['summary']['total_processed']} carriers")

# Search functionality
search_result = client.search_carriers("MSC")
print(f"Found {len(search_result['matches'])} matches")
```

#### Direct Module Import
```python
from carrier_matcher import match_carrier, load_master_data

# Load master data
master_data = load_master_data()

# Match with custom data
result = match_carrier("MSC", master_data)
```

### 2. REST API Usage

#### Start API Server
```bash
source venv/bin/activate
python3 scac_api.py
# Server runs on http://localhost:5000
```

#### API Endpoints
- `GET /health` - Health check
- `POST /match` - Match single carrier
- `POST /batch_match` - Match multiple carriers  
- `GET /search` - Search carriers
- `GET /stats` - Get statistics

#### Python API Client
```python
import requests

# Single match
response = requests.post('http://localhost:5000/match', 
                        json={'carrier_name': 'MSC'})
result = response.json()
print(result['chosen_scac'])  # "MSCU"

# Batch match
response = requests.post('http://localhost:5000/batch_match',
                        json={'carrier_names': ['MSC', 'Maersk', 'COSCO']})
batch_result = response.json()
print(batch_result['summary'])
```

#### JavaScript/Node.js
```javascript
const axios = require('axios');

async function getSCACCode(carrierName) {
    const response = await axios.post('http://localhost:5000/match', {
        carrier_name: carrierName
    });
    return response.data.chosen_scac;
}

// Usage
const scacCode = await getSCACCode('MSC');
console.log(scacCode); // "MSCU"
```

#### cURL Examples
```bash
# Health check
curl -X GET http://localhost:5000/health

# Match single carrier
curl -X POST http://localhost:5000/match \
     -H 'Content-Type: application/json' \
     -d '{"carrier_name": "MSC", "include_validation": true}'

# Batch match
curl -X POST http://localhost:5000/batch_match \
     -H 'Content-Type: application/json' \
     -d '{"carrier_names": ["MSC", "Maersk", "COSCO"]}'

# Search carriers
curl -X GET 'http://localhost:5000/search?q=MSC&limit=10'
```

### 3. Output Format

The system returns a comprehensive JSON object with the following structure:

```json
{
  "result": "match" | "ambiguous" | "no_match",
  "input": "<raw input string>",
  "best_score": <number or null>,
  "chosen_scac": "<SCAC or null>",
  "master_record": <object or null>,
  "alternatives": [
    {"score": <number>, "SCAC": "<code>", "Name": "<short>", "Shipping Lines Name": "<long>"}
  ],
  "reasoning": "<1–3 line concise rationale>",
  "validation": {
    "is_valid": true | false,
    "confidence": "very_high" | "high" | "medium" | "low",
    "validation_score": <0.0-1.0>,
    "checks_passed": ["SCAC format valid", "High name similarity", ...],
    "checks_failed": ["Low word overlap", ...],
    "warnings": ["Company name fields seem inconsistent", ...]
  }
}
```

### 4. Multi-Validation System

The system includes comprehensive validation checks:

1. **SCAC Code Format** - Validates 4 uppercase letters
2. **Input Contains SCAC** - Checks if input contains the SCAC code
3. **Name Similarity** - Jaro-Winkler similarity validation
4. **Core Word Overlap** - Analyzes word overlap between input and records
5. **Score Threshold** - Validates matching score meets minimum requirements
6. **Company Name Consistency** - Checks internal field consistency

**Confidence Levels:**
- **very_high**: 90-100% validation score
- **high**: 80-89% validation score  
- **medium**: 60-79% validation score
- **low**: <60% validation score (flagged for review)

## Matching Rules

### 1. Normalization
- Lowercase and trim whitespace
- Remove punctuation and diacritics
- Remove common company stopwords: "shipping", "lines", "co", "inc", "ltd", "transport", etc.
- Apply synonyms: "msc" → "mediterranean shipping", "maersk line" → "maersk"
- Handle location-specific carriers (e.g., "HAPAG-LLOYD (THAILAND) LTD." → "hapag-lloyd")

### 2. Enhanced Scoring (Priority Order)
- **SCAC exact match**: +1.00 (if input is 3-4 capital letters matching SCAC)
- **Code exact match**: +0.95
- **Exact name match**: +0.90
- **Perfect core name match**: +0.30 (bonus for extracted core names)
- **Specific company name match**: +0.50 (non-generic words)
- **Jaro-Winkler similarity**: +0.80 (≥0.94), +0.65 (0.90-0.94), +0.50 (0.85-0.90)
- **Token overlap**: +0.40 (≥80% overlap)
- **Abbreviation match**: +0.30 (prefix matching)
- **Multi-word company matching**: +0.20 (multiple core words in field)

### 3. Decision Thresholds
- **Clear Match**: score ≥ 0.82 AND lead over #2 ≥ 0.07
- **Match**: score ≥ 0.75 AND (lead ≥ 0.07 OR single candidate)
- **Ambiguous**: 0.75 ≤ score < 0.82 OR lead < 0.07
- **No Match**: score < 0.75

## Examples

### Successful Matches with Validation

```python
from scac_client import match_scac

# SCAC code match (very high confidence)
result = match_scac("MSCU")
# Result: {"result": "match", "chosen_scac": "MSCU", "best_score": 1.0, 
#          "validation": {"confidence": "very_high", "validation_score": 1.0}}

# Company name match (high confidence)
result = match_scac("MSC")
# Result: {"result": "match", "chosen_scac": "MSCU", "best_score": 0.9,
#          "validation": {"confidence": "very_high", "validation_score": 0.917}}

# Location-specific carrier (high confidence)
result = match_scac("HAPAG-LLOYD (THAILAND) LTD.")
# Result: {"result": "match", "chosen_scac": "HLCU", "best_score": 1.55,
#          "validation": {"confidence": "high", "validation_score": 0.850}}

# Fuzzy match with medium confidence
result = match_scac("COSCO SHIPPING Lines (Singapore) Pte Ltd")
# Result: {"result": "match", "chosen_scac": "COSU", "best_score": 1.0,
#          "validation": {"confidence": "medium", "validation_score": 0.800}}
```

### Batch Processing

```python
from scac_client import SCACClient

client = SCACClient()
carriers = ["MSC", "Maersk", "COSCO", "YANG MING", "ZIM"]

batch_result = client.batch_match(carriers)
print(f"Processed: {batch_result['summary']['total_processed']}")
print(f"Matches: {batch_result['summary']['matches']}")
print(f"No matches: {batch_result['summary']['no_matches']}")

# Individual results
for i, result in enumerate(batch_result['results']):
    carrier = carriers[i]
    if result['result'] == 'match':
        scac = result['chosen_scac']
        confidence = result['validation']['confidence']
        print(f"{carrier} -> {scac} ({confidence})")
```

### No Match

```python
result = match_scac("Unknown Carrier XYZ")
# Result: {"result": "no_match", "best_score": 0.0, 
#          "reasoning": "No records meet minimum threshold (0.75)"}
```

## Master Data Format

Your master data should be a list of dictionaries with at least these fields:

```json
[
  {
    "Shipping Lines Name": "Full company name",
    "Name": "Short name or alias", 
    "SCAC": "4-letter code",
    "Code": "Internal code (often same as SCAC)",
    "Owner": "Numeric ID or other identifier"
  }
]
```

## Running Examples

### Command Line Tools

```bash
# Run basic test cases with real SCAC data
python3 carrier_matcher.py

# Run comprehensive examples
python3 example_usage.py

# Interactive CLI for testing
python3 cli_matcher.py

# Batch mode CLI
python3 cli_matcher.py MSC Maersk APL "CMA CGM"

# Validation system demo
python3 validation_demo.py

# API usage examples
python3 api_usage_example.py
```

### API Server

```bash
# Start API server
source venv/bin/activate
python3 scac_api.py

# Test API endpoints
curl -X GET http://localhost:5000/health
curl -X POST http://localhost:5000/match -H 'Content-Type: application/json' -d '{"carrier_name": "MSC"}'
```

## Key Features

- **Deterministic**: Same input always produces same output
- **Safe**: Never invents SCACs or fields
- **Transparent**: Provides detailed reasoning for all decisions
- **Robust**: Handles edge cases like missing data gracefully
- **Fast**: Efficient matching algorithm suitable for batch processing
- **Validated**: Multi-validation system with confidence scoring
- **Flexible**: Available as Python module and REST API
- **Production-ready**: Comprehensive error handling and logging

## Dataset

The system comes with a comprehensive SCAC dataset (`SCAC.json`) containing **185 shipping carriers** including:

- **Major carriers**: MSC (MSCU), Maersk (MAEU), COSCO (COSU), Hapag-Lloyd (HLCU)
- **Regional carriers**: APL (APLU), CMA CGM (CMDU), Evergreen (EGLV), ONE (ONEY)
- **Specialized carriers**: Alaska Marine Lines (AKMR), Arkas (ARKU)

## Use Cases

- **Document processing**: Extract SCAC codes from shipping documents
- **Data cleaning**: Standardize carrier names in databases  
- **API integration**: Match user input to master shipping data
- **Batch processing**: Process large volumes of carrier names
- **Quality assurance**: Validate carrier name consistency with confidence scoring
- **Interactive testing**: Use CLI for quick carrier lookups
- **Web applications**: Integrate via REST API for any programming language
- **Microservices**: Deploy as standalone API service
- **Data pipelines**: Process carrier data in ETL workflows
- **Business intelligence**: Analyze carrier data with validated SCAC codes

## File Structure

```
scac-agent/
├── carrier_matcher.py      # Core matching engine
├── scac_client.py          # Python client library
├── scac_api.py            # Flask REST API server
├── cli_matcher.py         # Command-line interface
├── example_usage.py       # Usage examples
├── validation_demo.py     # Validation system demo
├── api_usage_example.py   # API usage examples
├── requirements.txt       # Python dependencies
├── SCAC.json             # Master dataset (185 carriers)
├── README.md             # This documentation
└── venv/                 # Virtual environment (created)
```

## Quick Start

1. **Python Module**: `from scac_client import match_scac; result = match_scac("MSC")`
2. **API Server**: `python3 scac_api.py` then `curl -X POST http://localhost:5000/match -d '{"carrier_name": "MSC"}'`
3. **CLI Tool**: `python3 cli_matcher.py MSC`
4. **Validation Demo**: `python3 validation_demo.py`
