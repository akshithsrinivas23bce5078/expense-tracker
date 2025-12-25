import importlib, traceback, inspect, sys

try:
    m = importlib.import_module('api_routes')
    print('module file:', getattr(m,'__file__',None))
    print('has api:', hasattr(m,'api'))
    print('public names:', [n for n in dir(m) if not n.startswith('_')])
    print('all names count:', len(list(dir(m))))
    print('\n__dict__ keys:', list(m.__dict__.keys()))
    try:
        print('\n--- inspect.getsource preview ---')
        src = inspect.getsource(m)
        print(repr(src)[:2000])
    except Exception as e:
        print('could not get source:', e)
    # read file directly
    fp = getattr(m,'__file__',None)
    if fp:
        print('\n--- raw file read ---')
        with open(fp, 'r', encoding='utf-8') as f:
            data = f.read()
        print(data[:2000])
except Exception:
    traceback.print_exc()
