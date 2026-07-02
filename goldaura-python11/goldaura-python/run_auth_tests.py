import os
import sys
import pytest

os.chdir(r'c:\Users\pisko\Downloads\goldaura-python11\goldaura-python')
sys.exit(pytest.main(['tests/test_auth_security.py', '-q']))
