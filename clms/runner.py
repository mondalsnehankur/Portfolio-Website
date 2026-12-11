"""Browser runner for the Campus Learning Management System.

A browser page cannot pause synchronously for input(), so this loader reads the
unmodified project files and, in memory only, turns every function that reaches
input() into an async function that awaits the terminal. Nothing on disk or in
the repository is changed. Only utilities.py and main.py contain such functions.
"""
import ast, sys, types

ORDER = ["utilities", "user", "student", "faculty", "administrator", "course", "academic", "main"]
ASYNC_INPUT = "_clms_input"


def _calls(node):
    for n in ast.walk(node):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            yield n.func.id


def make_async(source, filename, imported=frozenset()):
    tree = ast.parse(source, filename)
    # drop the `if __name__ == "__main__":` launcher; run() calls main() itself
    tree.body = [n for n in tree.body if not (isinstance(n, ast.If) and "__name__" in ast.dump(n.test))]
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    waits = {name for name, fn in funcs.items() if "input" in set(_calls(fn))} | set(imported)
    changed = True
    while changed:
        changed = False
        for name, fn in funcs.items():
            if name not in waits and waits & set(_calls(fn)):
                waits.add(name); changed = True

    class T(ast.NodeTransformer):
        def visit_Call(self, node):
            self.generic_visit(node)
            if isinstance(node.func, ast.Name):
                if node.func.id == "input":
                    node.func.id = ASYNC_INPUT
                    return ast.copy_location(ast.Await(value=node), node)
                if node.func.id in waits:
                    return ast.copy_location(ast.Await(value=node), node)
            return node

    tree = T().visit(tree)
    for i, n in enumerate(tree.body):
        if isinstance(n, ast.FunctionDef) and n.name in waits:
            a = ast.AsyncFunctionDef(name=n.name, args=n.args, body=n.body,
                                     decorator_list=n.decorator_list, returns=n.returns,
                                     type_comment=None)
            tree.body[i] = ast.copy_location(a, n)
    ast.fix_missing_locations(tree)
    return tree, waits


def _install_pbkdf2():
    """Pyodide's default hashlib has no pbkdf2_hmac (it needs OpenSSL, a large extra download).
    This is a standard PBKDF2-HMAC built on hashlib's own hash objects, so hashes are identical."""
    import hashlib
    if hasattr(hashlib, "pbkdf2_hmac"):
        return

    def pbkdf2_hmac(hash_name, password, salt, iterations, dklen=None):
        proto = hashlib.new(hash_name)
        size, block = proto.digest_size, proto.block_size
        dklen = dklen or size
        if len(password) > block:
            password = hashlib.new(hash_name, password).digest()
        password = password.ljust(block, b"\0")
        inner = hashlib.new(hash_name, bytes(c ^ 0x36 for c in password))
        outer = hashlib.new(hash_name, bytes(c ^ 0x5C for c in password))

        def prf(data):
            i = inner.copy(); i.update(data)
            o = outer.copy(); o.update(i.digest())
            return o.digest()

        out = b""
        index = 1
        while len(out) < dklen:
            u = prf(salt + index.to_bytes(4, "big"))
            t = int.from_bytes(u, "big")
            for _ in range(iterations - 1):
                u = prf(u)
                t ^= int.from_bytes(u, "big")
            out += t.to_bytes(size, "big")
            index += 1
        return out[:dklen]

    hashlib.pbkdf2_hmac = pbkdf2_hmac


class _Out:
    def __init__(self, write): self._w = write
    def write(self, s):
        if s: self._w(str(s))
        return len(s)
    def flush(self): pass
    def isatty(self): return False


async def run(sources, js_write, js_read):
    """sources: {module_name: source_text}. Runs main() to completion."""
    for name in ORDER:
        sys.modules.pop(name, None)
    _install_pbkdf2()
    sys.stdout = _Out(js_write); sys.stderr = _Out(js_write)

    async def _clms_input(prompt=""):
        return await js_read(str(prompt))

    mods = {}
    shared = set()  # async functions defined by earlier modules
    for name in ORDER:
        mod = types.ModuleType(name)
        mod.__file__ = "/clms/%s.py" % name
        mod.__dict__[ASYNC_INPUT] = _clms_input
        sys.modules[name] = mod
        if name in ("utilities", "main"):
            tree, waits = make_async(sources[name], mod.__file__, shared)
            shared |= waits
            code = compile(tree, mod.__file__, "exec")
        else:
            code = compile(sources[name], mod.__file__, "exec")
        exec(code, mod.__dict__)
        mods[name] = mod
    try:
        await mods["main"].main()
    except KeyboardInterrupt:
        print("\n\nApplication interrupted. Goodbye!")
