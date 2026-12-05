"""pytest 收集时把 ``code/`` 加入 sys.path，使 ``import mseg`` 生效。

unittest 运行时改用 ``python -m unittest discover -s code/tests -t code``，
由 ``-t code`` 完成同样的路径注入。
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
