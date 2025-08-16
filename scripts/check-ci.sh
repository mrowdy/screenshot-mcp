#!/bin/bash
# Script to check if code will pass CI locally (Unix version)

set -e

echo "🔧 Running CI checks locally..."

# Check Python formatting
echo ""
echo "📝 Checking Python formatting..."
if ! ruff format --check src_py/ tests/; then
    echo "❌ Formatting check failed!"
    echo "To fix: ruff format src_py/ tests/"
    exit 1
fi
echo "✅ Python formatting is correct"

# Check Python linting
echo ""
echo "🔍 Running Python linting..."
if ! ruff check src_py/ tests/; then
    echo "❌ Linting check failed!"
    echo "To fix: ruff check --fix src_py/ tests/"
    exit 1
fi
echo "✅ Python linting passed"

# Check type checking
echo ""
echo "🔍 Running type checking..."
if ! mypy src_py/; then
    echo "⚠️  Type checking has issues (CI allows this to fail)"
else
    echo "✅ Type checking passed"
fi

# Run tests
echo ""
echo "🧪 Running Python tests..."
if ! pytest tests/ -v -m "not windows"; then
    echo "❌ Unit tests failed!"
    exit 1
fi
echo "✅ Unit tests passed"

# Check Rust formatting
echo ""
echo "🦀 Checking Rust formatting..."
if ! (cd rust_helper && cargo fmt --all --check); then
    echo "❌ Rust formatting check failed!"
    echo "To fix: cd rust_helper && cargo fmt --all"
    exit 1
fi
echo "✅ Rust formatting is correct"

# Check Rust linting
echo ""
echo "🔍 Running Rust linting..."
if ! (cd rust_helper && cargo clippy --all-targets --all-features -- -D warnings); then
    echo "❌ Rust linting failed!"
    exit 1
fi
echo "✅ Rust linting passed"

echo ""
echo "🎉 All CI checks passed! Your code is ready for CI."