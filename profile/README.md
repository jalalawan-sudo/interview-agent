# Drop Your Resume Here

Place your resume in this directory and Interview Agent will automatically load it.

## Supported Formats

| Format | Extension | Notes |
|--------|-----------|-------|
| PDF | `.pdf` | Best quality -- preserves all content |
| Word Document | `.docx` | Recommended for editable resumes |
| Markdown | `.md` | Great for developers |
| Plain Text | `.txt` | Simple fallback |

## Instructions

1. Copy your resume file into this `profile/` directory
2. Name it anything you like (e.g., `resume.pdf`, `my_resume.docx`)
3. Run `python interview_agent.py`

The agent will find the file automatically. If you have multiple files, it loads
the first one alphabetically. Remove or rename files you do not want loaded.

## Privacy

Your resume stays on your machine. It is sent to the Claude API (Anthropic)
only when you run a session -- it is not stored on any server.

The `.gitignore` is pre-configured to exclude all resume files from version
control (except `sample_profile.md`), so you will not accidentally commit
personal information.

## Troubleshooting

**PDF not loading?** Make sure `pdfplumber` is installed: `pip install pdfplumber`

**DOCX not loading?** Make sure `python-docx` is installed: `pip install python-docx`

**Name not recognized?** The agent reads your name from the first line of your
resume. Make sure your name is the first non-empty line.
