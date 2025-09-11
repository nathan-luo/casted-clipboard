# Casted Clipboard

A smarter text splitter for LLM interactions with an intuitive GUI interface.

## Overview

Casted Clipboard helps you split large text documents into manageable chunks for Large Language Model (LLM) interactions. Whether you're working with lengthy documents, code files, or research papers, this tool intelligently divides your content while preserving context and structure.

## Features

- **Smart Text Splitting**: Intelligently splits text at natural boundaries (words, sentences, paragraphs)
- **Multiple Split Modes**: 
  - Fixed number of parts
  - Maximum characters per part
- **Code-Aware**: Avoids splitting inside code blocks (triple backticks)
- **Guidance Prefixes**: Automatically adds helpful context prefixes for multi-part LLM conversations
- **Easy Copying**: One-click copying with sequential workflow support
- **Export Options**: Save split parts as individual text files
- **Live Statistics**: Real-time character, word, paragraph, and token counting
- **File Operations**: Load from and save to text files

## Installation

### From PyPI (Recommended)

```bash
pip install casted-clipboard
```

### From Source

```bash
git clone https://github.com/yourusername/casted-clipboard.git
cd casted-clipboard
pip install -e .
```

## Usage

### Command Line

Launch the application:

```bash
casted-clipboard
```

### GUI Interface

1. **Paste or Load Text**: Add your content to the input area
2. **Configure Split Settings**:
   - Choose split mode (parts or max characters)
   - Set boundary type (character, word, sentence, paragraph)
   - Enable guidance prefixes for LLM conversations
3. **Split**: Click "Split" or press Ctrl+Enter
4. **Copy Parts**: Use "Copy Next" (F6) for sequential copying or copy specific parts
5. **Export**: Save all parts as separate files if needed

### Key Features

#### Split Modes
- **Parts Mode**: Divide text into a specific number of equal parts
- **Max Characters Mode**: Split text into chunks with a maximum character limit

#### Boundary Types
- **Character**: Split at exact character positions
- **Word**: Split at word boundaries (preserves whole words)
- **Sentence**: Split at sentence endings
- **Paragraph**: Split at paragraph breaks

#### Guidance Prefixes
When enabled, automatically adds instructional prefixes like:
- `[This is part 1 of 3. Please wait for all parts before responding.]`
- `[This is part 2 of 3. Please wait for all parts before responding.]`
- `[This is part 3 of 3 - the final part. You may now respond.]`

### Keyboard Shortcuts

- **Ctrl+Enter**: Split text
- **F6**: Copy next part in sequence
- **Ctrl+S**: Save original text
- **Ctrl+L**: Clear all content

## Requirements

- Python 3.8+
- tkinter (usually included with Python)

## Technical Details

### Smart Splitting Algorithm

The application uses an intelligent splitting algorithm that:

1. **Respects Boundaries**: Attempts to split at natural language boundaries
2. **Avoids Code Blocks**: Detects triple-backtick code fences and avoids splitting within them
3. **Balances Chunks**: When using parts mode, adjusts splits to create roughly equal-sized segments
4. **Fallback Protection**: Ensures progress even when ideal boundaries aren't found

### Token Estimation

Provides approximate token counts using a 4:1 character-to-token ratio, useful for LLM context planning.

## Use Cases

- **Research Papers**: Split long academic papers for LLM analysis
- **Code Review**: Break down large codebases for AI-assisted review
- **Documentation**: Divide lengthy documentation for processing
- **Content Analysis**: Split articles, books, or reports for systematic analysis
- **Translation**: Process large texts in manageable chunks

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Changelog

### v0.2.0
- Initial release with core splitting functionality
- GUI interface with Tkinter
- Support for multiple boundary types
- Code-aware splitting
- Export and file operations

## Support

If you encounter any issues or have feature requests, please open an issue on the GitHub repository.