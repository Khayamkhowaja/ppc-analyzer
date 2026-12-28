import os,sys,subprocess,threading,time,uvicorn
sys.path.insert(0,"tests")
from conftest import clients,app,settings
from fastapi.staticfiles import StaticFiles
settings["APP_ORIGIN"]="http://127.0.0.1:8515"
app.mount("/",StaticFiles(directory="../frontend/dist",html=True))
fixture=clients.__wrapped__()
_,_,password=next(fixture)
server=uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=8515,log_level="error"))
thread=threading.Thread(target=server.run,daemon=True)
thread.start()
try:
    time.sleep(1)
    assert server.started
    subprocess.run(["node","../scripts/check_reports.cjs"],env=dict(os.environ,DEMO_PASSWORD=password),check=True)
finally:
    server.should_exit=True
    thread.join(3)
    fixture.close()
