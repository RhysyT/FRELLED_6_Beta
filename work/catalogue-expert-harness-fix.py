from pathlib import Path
p=Path('FRELLED 6/tools/check_catalogue_expert_gui.py');s=p.read_text(encoding='utf-8').replace('main in bpy.context.window_manager.windows','main in list(bpy.context.window_manager.windows)');p.write_text(s,encoding='utf-8')
