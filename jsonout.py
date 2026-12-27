"""--json for every command: one JSON object on standard output, the text goes to standard error.

{"exit": <exit code>, "output": [<the lines of text>], ...figures the command adds with add()}"""

import contextlib
import io
import json
import sys

data = {}


def add(**values):
    data.update(values)


class Tee(io.StringIO):
    def write(self, text):
        sys.__stderr__.write(text)
        return super().write(text)


def run(main):
    """Runs main(); with --json (anywhere before "--") its result is printed as JSON."""
    end = sys.argv.index("--") if "--" in sys.argv else len(sys.argv)
    if "--json" not in sys.argv[1:end]:
        return main()
    sys.argv.remove("--json")
    data.clear()
    text, out = Tee(), sys.stdout
    with contextlib.redirect_stdout(text):
        try:
            code = main()
        except SystemExit as e:
            code = e.code
            if isinstance(code, str):
                print(code)
                code = 1
        except Exception as e:  # the caller still gets an object
            print("ERROR: %s" % e)
            code = 2
    json.dump({"exit": code or 0, "output": text.getvalue().splitlines(), **data}, out, ensure_ascii=False)
    out.write("\n")
    return code
