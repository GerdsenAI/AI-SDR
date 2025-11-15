#!/bin/bash
# Create and push a new release tag
# Usage: ./create_release.sh [version]
# Example: ./create_release.sh 1.1.0

set -e

# Get version from argument or ask
if [ -z "$1" ]; then
    echo "Enter version number (e.g., 1.1.0):"
    read VERSION
else
    VERSION="$1"
fi

# Validate version format
if ! [[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "Error: Invalid version format. Use X.Y.Z (e.g., 1.1.0)"
    exit 1
fi

echo "=================================="
echo "Creating Release v${VERSION}"
echo "=================================="
echo ""

# Check if working tree is clean
if ! git diff-index --quiet HEAD --; then
    echo "Error: Working tree has uncommitted changes."
    echo "Please commit or stash changes before creating a release."
    exit 1
fi

# Check if on master/main branch
BRANCH=$(git branch --show-current)
if [[ "$BRANCH" != "master" ]] && [[ "$BRANCH" != "main" ]]; then
    echo "Warning: Not on master/main branch (current: $BRANCH)"
    echo "Continue anyway? (y/n)"
    read -r response
    if [[ "$response" != "y" ]]; then
        exit 1
    fi
fi

# Update version in files
echo "Updating version in files..."

# Update main.py
if [ -f "main.py" ]; then
    sed -i.bak "s/Version [0-9]\+\.[0-9]\+\.[0-9]\+/Version $VERSION/g" main.py
    rm -f main.py.bak
fi

# Update AI-SDR.spec
if [ -f "AI-SDR.spec" ]; then
    sed -i.bak "s/version='[0-9]\+\.[0-9]\+\.[0-9]\+'/version='$VERSION'/g" AI-SDR.spec
    sed -i.bak "s/'CFBundleShortVersionString': '[0-9]\+\.[0-9]\+\.[0-9]\+'/'CFBundleShortVersionString': '$VERSION'/g" AI-SDR.spec
    sed -i.bak "s/'CFBundleVersion': '[0-9]\+\.[0-9]\+\.[0-9]\+'/'CFBundleVersion': '$VERSION'/g" AI-SDR.spec
    rm -f AI-SDR.spec.bak
fi

# Update build scripts
if [ -f "build_scripts/build_macos.sh" ]; then
    sed -i.bak "s/VERSION=\"[0-9]\+\.[0-9]\+\.[0-9]\+\"/VERSION=\"$VERSION\"/g" build_scripts/build_macos.sh
    rm -f build_scripts/build_macos.sh.bak
fi

if [ -f "build_scripts/build_windows.bat" ]; then
    sed -i.bak "s/set VERSION=[0-9]\+\.[0-9]\+\.[0-9]\+/set VERSION=$VERSION/g" build_scripts/build_windows.bat
    rm -f build_scripts/build_windows.bat.bak
fi

if [ -f "build_scripts/installer.iss" ]; then
    sed -i.bak "s/#define MyAppVersion \"[0-9]\+\.[0-9]\+\.[0-9]\+\"/#define MyAppVersion \"$VERSION\"/g" build_scripts/installer.iss
    rm -f build_scripts/installer.iss.bak
fi

echo "Version updated to $VERSION"
echo ""

# Check if CHANGELOG.md has entry for this version
if [ -f "CHANGELOG.md" ]; then
    if ! grep -q "\[$VERSION\]" CHANGELOG.md; then
        echo "Warning: CHANGELOG.md does not have an entry for version $VERSION"
        echo "Add changelog entry? (y/n)"
        read -r response
        if [[ "$response" == "y" ]]; then
            echo "Please edit CHANGELOG.md manually and run this script again."
            exit 1
        fi
    fi
fi

# Commit version changes
echo "Committing version changes..."
git add -A
git commit -m "Release v${VERSION}" || true

# Create tag
echo "Creating tag v${VERSION}..."
git tag -a "v${VERSION}" -m "Release version ${VERSION}"

# Push changes and tag
echo ""
echo "Push to remote? This will:"
echo "  1. Push commits to origin"
echo "  2. Push tag v${VERSION}"
echo "  3. Trigger GitHub Actions build"
echo "  4. Create GitHub release with binaries"
echo ""
echo "Continue? (y/n)"
read -r response

if [[ "$response" == "y" ]]; then
    echo "Pushing to remote..."
    git push origin "$BRANCH"
    git push origin "v${VERSION}"

    echo ""
    echo "=================================="
    echo "Release Created Successfully!"
    echo "=================================="
    echo ""
    echo "Tag: v${VERSION}"
    echo "GitHub Actions will build binaries for:"
    echo "  - Windows (installer + zip)"
    echo "  - macOS (app + dmg)"
    echo "  - Linux (tar.gz)"
    echo ""
    echo "Check build progress:"
    echo "  https://github.com/GerdsenAI/AI-SDR/actions"
    echo ""
    echo "Release will be available at:"
    echo "  https://github.com/GerdsenAI/AI-SDR/releases/tag/v${VERSION}"
    echo ""
else
    echo ""
    echo "Tag created locally but not pushed."
    echo "To push later:"
    echo "  git push origin $BRANCH"
    echo "  git push origin v${VERSION}"
    echo ""
    echo "To delete local tag:"
    echo "  git tag -d v${VERSION}"
    echo ""
fi
