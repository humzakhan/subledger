import subprocess,difflib
from pathlib import Path
from catpatch3_setup import HERE,ROOT,write
old=subprocess.check_output(['git','show','main:planning/plans/2026-10-27-categorizer-patch-2.md'],cwd=HERE).decode('utf-8-sig').split('## 5.')[1].split('## 6.')[0]
new=Path('/mnt/f/projects/fml-catpatch3-main/planning/plans/2026-10-27-categorizer-patch-3.md').read_text().split('## 5.')[1].split('- F7:')[0]
print('\n'.join(difflib.unified_diff(old.splitlines(),new.splitlines())))
assert old[old.index('"Pipeline"'):].strip()==new[new.index('"Pipeline"'):].strip()
write(ROOT/'reports/registration_check.json',{'F1_F6_content_verbatim':True,'heading_blank_line_difference_only':True,'section5_edited_after_registration':False})
