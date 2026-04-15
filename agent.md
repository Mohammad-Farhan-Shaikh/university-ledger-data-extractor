# University Ledger Data Extractor - Agent.md

## Project Overview

The University Ledger Data Extractor is a production-grade system designed to automatically extract structured student ledger data from PDF files (both text-based and scanned/image-based) into a clean CSV format. The primary goal is to accurately capture key student information including Student Name, Seat/Roll No, Mother's Name, Subject-wise Marks (Internal, External, Total, Grade), and SGPA/CGPA from university examination ledgers, handling inconsistent layouts and ensuring data integrity through validation.

## Tech Stack

- **Programming Language**: Python 3.8+
- **PDF Processing**: 
  - pdfplumber for text-based PDFs
  - PaddleOCR for scanned/image portions (free and open-source)
- **Data Manipulation**: Pandas for data structuring and CSV export
- **Avoided Technologies**: No heavy frameworks like TensorFlow/PyTorch for OCR (using lightweight PaddleOCR), no web frameworks, no databases - keep it minimal and script-based.

## Architectural Rules

### Page Segmentation
- Identify repeating "Student Blocks" by detecting horizontal separators (lines, whitespace gaps) or consistent Seat No patterns
- Group content into student records based on coordinate positioning and structural patterns
- Handle multi-page documents by maintaining state across pages for incomplete records

### Data Extraction
- **Hybrid Approach**: Use regex patterns for structured data like marks, grades, and identifiers; use coordinate-based grouping for names and free-text fields
- **Field Mapping**:
  - Student Name: Extract from name sections using position-based clustering
  - Seat/Roll No: Regex pattern for alphanumeric codes
  - Mother's Name: Position-based extraction near student name
  - Subject-wise Marks: Regex for numeric patterns with labels (Internal/External/Total)
  - Grades: Character-based extraction with validation
  - SGPA/CGPA: Numeric extraction with decimal handling

### Accuracy Logic
- **Validation Layer**: Strict mathematical checks
  - Internal + External = Total (within tolerance for rounding)
  - Total marks map to correct Grade bands
  - SGPA/CGPA within valid ranges (0-10 typically)
- **Flagging System**: Mark records as "VALID", "REVIEW", or "ERROR" based on validation failures
- **Confidence Scoring**: Assign confidence levels to extractions for manual review prioritization

## What to Do / What Not to Do

### Do:
- Write modular, testable functions with clear responsibilities
- Use type hints and docstrings for all functions
- Handle exceptions gracefully with specific error messages
- Log processing steps and errors for debugging
- Validate inputs and outputs at each stage
- Follow PEP 8 style guidelines
- Use relative paths and environment variables for configuration
- Test with multiple PDF samples to ensure robustness

### Do Not:
- Hardcode file paths or magic numbers
- Assume PDF layouts are consistent - handle variations
- Use print statements for production logging - use logging module
- Install or rely on system-level packages without user approval
- Process files in-place - work with copies
- Skip validation steps even for "simple" cases
- Use deprecated libraries or insecure practices
- Over-engineer simple solutions

## Roadmap

### Phase 1: Preprocessing
- PDF type detection (text vs scanned)
- Basic text extraction using pdfplumber
- OCR fallback for scanned portions using PaddleOCR
- Text cleaning and normalization

### Phase 2: Segmentation
- Page layout analysis
- Student block identification and separation
- Coordinate mapping for field positioning
- Pattern recognition for consistent structures

### Phase 3: Extraction
- Regex pattern development for marks and identifiers
- Coordinate-based name extraction
- Subject parsing and mark categorization
- Grade and GPA extraction

### Phase 4: Validation
- Mathematical validation of marks
- Grade mapping verification
- Data completeness checks
- Confidence scoring and flagging

### Phase 5: Export
- CSV formatting with proper headers
- Error reporting and review flagging
- Batch processing capabilities
- Output validation and cleanup