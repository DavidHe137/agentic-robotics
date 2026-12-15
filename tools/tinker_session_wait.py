"""Poll once a minute until Tinker lets this account open a session again; report how long it took."""
import time, tinker
t0 = time.time()
for i in range(55):
    svc = tinker.ServiceClient()
    try:
        svc.create_sampling_client(base_model="thinkingmachines/Inkling-2-Mini:peft:65536:free")
        print(f"OPEN_OK after {round(time.time()-t0)} s of polling", flush=True)
        svc.close("success").result(); break
    except Exception as exc:
        print(f"{time.strftime('%H:%M:%S', time.gmtime())} still refused: {str(exc)[:80]}", flush=True)
        try: svc.close("errored").result()
        except Exception: pass
    time.sleep(60)
