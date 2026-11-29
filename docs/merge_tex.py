import os
import subprocess
import glob
import re

template_path = r"FYP_Report.tex"
with open(template_path, 'r', encoding='utf-8') as f:
    template = f.read()

# Extract preamble and frontmatter up to \listoftables
match = re.search(r'(.*?\\listoftables)', template, re.DOTALL)
if not match:
    print("Could not find listoftables")
    exit(1)

preamble = match.group(1)

# Fix preamble to support Pandoc's LaTeX output without crashing
missing_packages = r"""
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{calc}
\providecommand{\tightlist}{%
  \setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}
"""
preamble = preamble.replace(r'\usepackage[utf8]{inputenc}', r'\usepackage[utf8]{inputenc}' + '\n' + missing_packages)

# Also, the abstract in the template should be updated with Step 03
try:
    with open('FYP Report/Step_03_Acknowledgements_and_Abstract.md', 'r', encoding='utf-8') as f:
        step3_text = f.read()
        abs_match = re.search(r'## Abstract\n(.*)', step3_text, re.DOTALL)
        if abs_match:
            abstract_md = abs_match.group(1).strip()
            abs_pattern = re.compile(r'\\begin\{abstract\}.*?\\end\{abstract\}', re.DOTALL)
            preamble = abs_pattern.sub(f'\\\\begin{{abstract}}\n{abstract_md}\n\\\\end{{abstract}}', preamble)
except Exception as e:
    print("Error reading abstract:", e)

# Now gather all Markdown files from Step 05 (Chapter 1) to Step 22
md_files = sorted(glob.glob('FYP Report/Step_*.md'))
chapter_files = [f for f in md_files if int(os.path.basename(f).split('_')[1]) >= 5]

merged_md = ""
for f in chapter_files:
    with open(f, 'r', encoding='utf-8') as file:
        merged_md += file.read() + "\n\n"

# Remove the ASCII art wireframes that caused the overlapping errors
merged_md = re.sub(r'```text.*?```', '\n> **[UI Image Placeholder: Please insert corresponding .png image here]**\n', merged_md, flags=re.DOTALL)

with open('temp_chapters.md', 'w', encoding='utf-8') as f:
    f.write(merged_md)

# Convert merged markdown to LaTeX using Pandoc
pandoc_exe = r"pandoc_dir\pandoc-3.1.1\pandoc.exe"

# Add --top-level-division=chapter so # becomes \chapter
cmd = [pandoc_exe, 'temp_chapters.md', '-f', 'markdown', '-t', 'latex', '--top-level-division=chapter', '-o', 'temp_chapters.tex']
subprocess.run(cmd, check=True)

with open('temp_chapters.tex', 'r', encoding='utf-8') as f:
    chapters_tex = f.read()

# Combine everything
final_tex = preamble + "\n\n" + chapters_tex + "\n\n\\end{document}\n"

# Pandoc generates \chapter{Chapter 1: INTRODUCTION}. We should just clean it up to \chapter{INTRODUCTION}
final_tex = re.sub(r'\\chapter\{Chapter \d+:\s*', r'\\chapter{', final_tex)

with open('FYP_Report_Complete.tex', 'w', encoding='utf-8') as f:
    f.write(final_tex)

print("Successfully merged and generated FYP_Report_Complete.tex")
