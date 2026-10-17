from pathlib import Path
p=Path('FRELLED 6/viewer/catalogue_queries.py');s=p.read_text(encoding='utf-8')
s=s.replace("        manifest=read_json(bpy.path.abspath(session.manifest))\n        if session.result_id==current.result_id: settings=session_settings(p)","        cache=Path(bpy.path.abspath(session.manifest))\n        if session.result_id!=current.result_id and (not cache.is_file() or not cache.with_name('table.vot').is_file()):\n            continue\n        manifest=read_json(cache)\n        if session.result_id==current.result_id: settings=session_settings(p)")
s=s.replace("        for record in answer['datasets']: add_session(scene,record,job['entries'][record['entry']][0])", "        for record in answer['datasets']:\n            manifest=read_json(record['manifest'])\n            if not manifest.get('complete') or manifest.get('version')!=science.VERSION or not Path(record['manifest']).with_name('table.vot').is_file():\n                raise ValueError('Downloaded result is incomplete. Previous results were retained.')\n        for record in answer['datasets']: add_session(scene,record,job['entries'][record['entry']][0])")
s=s.replace("    if not rows: return", "    if not rows: return")
s=s.replace("            'CANCEL':'Cancel the current job and retain previous results and markers'", "            'DOCS':'Open the selected catalogue documentation',\n            'CANCEL':'Cancel the current job and retain previous results and markers'")
s=s.replace("        if action=='CANCEL': cancel(); return", "        if action=='CANCEL': cancel(); return\n        if action=='DOCS': webbrowser.open(services.catalogue_url(p.provider,p.table_name)); return")
s=s.replace("            row=layout.row(align=True); row.prop(p,'table_search',icon='VIEWZOOM');", "            button(layout,'Catalogue documentation','DOCS',icon='HELP')\n            row=layout.row(align=True); row.prop(p,'table_search',icon='VIEWZOOM');")
s=s.replace("        row.label(text=col.description[:88] or col.datatype)", "        row.label(text=col.description[:88] or col.datatype)\n        op=row.operator('frelled.catalogue_column_info',text='',icon='INFO'); op.column_name=col.name")
a=s.index('class FRELLED_OT_catalogue_dialog(')
s=s[:a]+'''class FRELLED_OT_catalogue_column_info(bpy.types.Operator):
    bl_idname='frelled.catalogue_column_info'
    bl_label='Catalogue column definition'
    column_name:StringProperty(options={'HIDDEN'})
    @classmethod
    def description(cls,context,properties):
        col=next((c for c in context.scene.frelled_catalogues.columns if c.name==properties.column_name),None)
        return (col.name+' ('+col.unit+') '+col.description) if col else 'Show the full column definition'
    def invoke(self,context,event):
        return context.window_manager.invoke_props_dialog(self,width=850,confirm_text='Close')
    def execute(self,context): return {'FINISHED'}
    def draw(self,context):
        import textwrap
        col=next((c for c in context.scene.frelled_catalogues.columns if c.name==self.column_name),None)
        if col:
            self.layout.label(text=col.name+' · '+col.datatype+' · '+(col.unit or 'No unit specified'))
            self.layout.label(text='UCD: '+(col.ucd or 'Not supplied'))
            for line in textwrap.wrap(col.description or 'No description supplied.',width=95): self.layout.label(text=line)


'''+s[a:]
s=s.replace("FRELLED_OT_catalogue_action,FRELLED_OT_catalogue_commit,FRELLED_OT_catalogue_dialog", "FRELLED_OT_catalogue_action,FRELLED_OT_catalogue_commit,FRELLED_OT_catalogue_column_info,FRELLED_OT_catalogue_dialog")
s=s.replace("op=row.operator('frelled.catalogue_column_info',text='',icon='INFO'); op.column_name=col.name", "row.operator_context='INVOKE_DEFAULT'\n        op=row.operator('frelled.catalogue_column_info',text='',icon='INFO'); op.column_name=col.name")
p.write_text(s,encoding='utf-8')
p=Path('FRELLED 6/viewer/catalogue_services.py');s=p.read_text(encoding='utf-8')
s += '''\n\ndef catalogue_url(provider,table):
    if provider=='VIZIER': return service(provider)['web']+'?'+urlencode({'-source':table})
    if provider=='IRSA': return 'https://irsa.ipac.caltech.edu/cgi-bin/Gator/nph-dd?'+urlencode(dict(catalog=table))
    if provider=='GAIA': return 'https://gea.esac.esa.int/archive/documentation/GDR3/'
    if provider=='SIMBAD': return 'https://simbad.cds.unistra.fr/guide/otypes.htx'
    return 'https://ned.ipac.caltech.edu/Documents/Guides/Interface/TAP'
'''
s=s.replace("    return dict(columns=metadata)", "    return dict(version=1,service=provider,table=table_name,columns=metadata,\n        capabilities=dict(builder=True,expert_adql=True,joins=True,asynchronous=True),\n        documentation=catalogue_url(provider,table_name))")
p.write_text(s,encoding='utf-8')
p=Path('FRELLED 6/viewer/catalogue_worker.py');s=p.read_text(encoding='utf-8')
s=s.replace("links=[dict(label=services.service(spec['provider'])['label'],url=services.service(spec['provider'])['web'])]", "links=[dict(label=services.service(spec['provider'])['label'],url=services.service(spec['provider'])['web']),\n                   dict(label='Catalogue documentation',url=services.catalogue_url(spec['provider'],spec['table']))]")
p.write_text(s,encoding='utf-8')
