import sys,time
sys.path.insert(0, 'C:\\Users\\rhysy\\Documents\\Codex\\FRELLED 6\\FRELLED 6\\viewer')
import External_RenderImages as renderer
def slow(i,proj,directory):
    time.sleep(1)
    return renderer.export(i,proj,directory)
if __name__=='__main__':
    renderer.BATCH_TIMEOUT=.01
    renderer.export=slow
    raise SystemExit(renderer.main())
