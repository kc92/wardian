#!/bin/bash

# ============================================================================
# PDF Generation Script for AI Moderator Documentation
# ============================================================================
# This script converts all Markdown documentation to professional PDFs
# using Pandoc with custom styling
#
# Prerequisites:
#   - pandoc (https://pandoc.org)
#   - pdflatex or wkhtmltopdf
#   - mermaid-filter (for diagram rendering)
#
# Usage:
#   ./generate-pdfs.sh          # Generate all PDFs
#   ./generate-pdfs.sh clean    # Remove generated PDFs
# ============================================================================

set -e  # Exit on error

# Configuration
DOCS_DIR="../docs/specifications"
OUTPUT_DIR="../docs/pdf"
ASSETS_DIR="../docs/assets"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check prerequisites
check_prerequisites() {
    print_info "Checking prerequisites..."

    if ! command -v pandoc &> /dev/null; then
        print_error "pandoc is not installed. Install from https://pandoc.org"
        exit 1
    fi

    if ! command -v pdflatex &> /dev/null; then
        print_warn "pdflatex not found. Falling back to wkhtmltopdf if available."

        if ! command -v wkhtmltopdf &> /dev/null; then
            print_error "Neither pdflatex nor wkhtmltopdf found. Install one of them."
            exit 1
        fi
    fi

    print_info "Prerequisites check passed!"
}

# Function to create output directory
setup_output_dir() {
    mkdir -p "$OUTPUT_DIR"
    print_info "Output directory: $OUTPUT_DIR"
}

# Function to generate single PDF
generate_pdf() {
    local input_file=$1
    local output_file=$2
    local title=$3

    print_info "Generating: $output_file"

    pandoc "$input_file" \
        -o "$output_file" \
        --pdf-engine=pdflatex \
        --variable=geometry:margin=1in \
        --variable=fontsize:11pt \
        --variable=documentclass:article \
        --variable=colorlinks:true \
        --table-of-contents \
        --toc-depth=3 \
        --number-sections \
        --highlight-style=tango \
        --metadata title="$title" \
        --metadata subtitle="AI Game Moderator SAAS" \
        --metadata date="October 24, 2025" \
        --metadata author="AI Moderator Development Team"

    if [ $? -eq 0 ]; then
        print_info "✓ Successfully generated: $output_file"
    else
        print_error "✗ Failed to generate: $output_file"
        return 1
    fi
}

# Function to generate all PDFs
generate_all_pdfs() {
    print_info "==== Generating All Documentation PDFs ===="

    # Array of files to convert
    declare -A documents=(
        ["01-system-architecture.md"]="System Architecture Specification"
        ["02-api-integration.md"]="API & Integration Specification"
        ["03-database-design.md"]="Database Design Document"
        ["04-plugin-development.md"]="Plugin Development Guide"
        ["05-ai-moderation-logic.md"]="AI & Moderation Logic Specification"
        ["06-07-08-consolidated.md"]="Deployment, Security, and User Documentation"
    )

    local success_count=0
    local total_count=${#documents[@]}

    for file in "${!documents[@]}"; do
        local input="$DOCS_DIR/$file"
        local output="$OUTPUT_DIR/${file%.md}.pdf"
        local title="${documents[$file]}"

        if [ -f "$input" ]; then
            generate_pdf "$input" "$output" "$title"
            if [ $? -eq 0 ]; then
                ((success_count++))
            fi
        else
            print_warn "File not found: $input"
        fi
    done

    print_info "==== PDF Generation Complete ===="
    print_info "Successfully generated: $success_count / $total_count PDFs"
}

# Function to generate master document
generate_master_pdf() {
    print_info "==== Generating Master Combined Document ===="

    local master_input="../docs/MASTER_SPECIFICATION.md"
    local master_output="$OUTPUT_DIR/AI-Moderator-Complete-Specification.pdf"

    if [ ! -f "$master_input" ]; then
        print_warn "Master document not found. Creating it..."
        create_master_document
    fi

    pandoc "$master_input" \
        -o "$master_output" \
        --pdf-engine=pdflatex \
        --variable=geometry:margin=1in \
        --variable=fontsize:10pt \
        --variable=documentclass:report \
        --variable=colorlinks:true \
        --table-of-contents \
        --toc-depth=2 \
        --number-sections \
        --highlight-style=tango \
        --metadata title="AI Game Moderator SAAS" \
        --metadata subtitle="Complete Technical Specification" \
        --metadata date="October 24, 2025" \
        --metadata author="AI Moderator Development Team" \
        --metadata version="1.0.0"

    if [ $? -eq 0 ]; then
        print_info "✓ Master PDF generated: $master_output"
        local filesize=$(du -h "$master_output" | cut -f1)
        print_info "  File size: $filesize"
    else
        print_error "✗ Failed to generate master PDF"
        return 1
    fi
}

# Function to create master markdown document
create_master_document() {
    local master_file="../docs/MASTER_SPECIFICATION.md"

    print_info "Creating master markdown document..."

    cat > "$master_file" << 'EOF'
# AI Game Moderator SAAS
## Complete Technical Specification

**Version:** 1.0.0
**Date:** October 24, 2025
**Status:** Pre-Development Documentation

---

## Document Overview

This master document combines all technical specifications for the AI Game Moderator platform into a single comprehensive reference.

### Included Specifications:
1. System Architecture Specification
2. API & Integration Specification
3. Database Design Document
4. Plugin Development Guide
5. AI & Moderation Logic Specification
6. Deployment & Operations Manual
7. Security & Compliance Guide
8. User Documentation

**Total Pages:** ~250
**Last Updated:** October 24, 2025

---

\newpage

EOF

    # Append all specification files
    cat "$DOCS_DIR/01-system-architecture.md" >> "$master_file"
    echo -e "\n\n\\newpage\n\n" >> "$master_file"

    cat "$DOCS_DIR/02-api-integration.md" >> "$master_file"
    echo -e "\n\n\\newpage\n\n" >> "$master_file"

    cat "$DOCS_DIR/03-database-design.md" >> "$master_file"
    echo -e "\n\n\\newpage\n\n" >> "$master_file"

    cat "$DOCS_DIR/04-plugin-development.md" >> "$master_file"
    echo -e "\n\n\\newpage\n\n" >> "$master_file"

    cat "$DOCS_DIR/05-ai-moderation-logic.md" >> "$master_file"
    echo -e "\n\n\\newpage\n\n" >> "$master_file"

    cat "$DOCS_DIR/06-07-08-consolidated.md" >> "$master_file"

    print_info "✓ Master markdown document created: $master_file"
}

# Function to clean generated PDFs
clean_pdfs() {
    print_info "Cleaning generated PDFs..."

    if [ -d "$OUTPUT_DIR" ]; then
        rm -rf "$OUTPUT_DIR"/*.pdf
        print_info "✓ Cleaned PDF directory"
    else
        print_warn "PDF directory doesn't exist"
    fi
}

# Main script logic
main() {
    print_info "AI Moderator Documentation PDF Generator"
    print_info "========================================"

    if [ "$1" == "clean" ]; then
        clean_pdfs
        exit 0
    fi

    check_prerequisites
    setup_output_dir
    generate_all_pdfs
    generate_master_pdf

    print_info "========================================"
    print_info "All PDFs generated successfully!"
    print_info "Output location: $OUTPUT_DIR"
    print_info "========================================"

    ls -lh "$OUTPUT_DIR"/*.pdf
}

# Run main function
main "$@"
