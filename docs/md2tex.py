import re
import sys

def convert_md_to_latex(md_path, tex_template_path, out_path):
    with open(md_path, 'r', encoding='utf-8') as f:
        md = f.read()

    # Basic regex replacements
    # Chapters
    md = re.sub(r'^#\s+(.+)$', r'\\chapter{\1}', md, flags=re.MULTILINE)
    # Sections
    md = re.sub(r'^##\s+(.+)$', r'\\section{\1}', md, flags=re.MULTILINE)
    # Subsections
    md = re.sub(r'^###\s+(.+)$', r'\\subsection{\1}', md, flags=re.MULTILINE)
    # Subsubsections
    md = re.sub(r'^####\s+(.+)$', r'\\subsubsection{\1}', md, flags=re.MULTILINE)
    
    # Bold
    md = re.sub(r'\*\*(.+?)\*\*', r'\\textbf{\1}', md)
    # Italic
    md = re.sub(r'\*(.+?)\*', r'\\textit{\1}', md)
    # Code blocks
    md = re.sub(r'`([a-z]*)\n(.*?)`', r'\\begin{verbatim}\n\2\\end{verbatim}', md, flags=re.DOTALL)
    # Inline code
    md = re.sub(r'(.+?)', r'\\texttt{\1}', md)

    # Wrap the document
    with open(tex_template_path, 'r', encoding='utf-8') as f:
        template = f.read()
    
    preamble = template.split(r'\begin{document}')[0] + r'\begin{document}' + '\n\n'
    postamble = r'\end{document}'

    final_tex = preamble + md + '\n' + postamble

    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(final_tex)

if __name__ == '__main__':
    convert_md_to_latex(r'd:\MY FYP\Project Code\DMRSCE-main\docs\FYP Report\D-MRSCE_Final_FYP_Report.md', 
                        r'd:\MY FYP\Project Code\DMRSCE-main\docs\FYP_Report.tex',
                        r'd:\MY FYP\Project Code\DMRSCE-main\docs\FYP_Report_Complete.tex')
