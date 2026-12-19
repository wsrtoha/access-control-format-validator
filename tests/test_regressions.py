"""Regression tests for defects found by the author's pre-delivery audit."""
import os
import subprocess
import time
import unittest

from support import ROOT, command, environment, expected

VALID = (b'{"left":{"bits":1,"fields":[{"name":"D","start":0,"width":1}],"order":"forward"},'
         b'"right":{"bits":1,"fields":[{"name":"D","start":0,"width":1}],"order":"forward"}}')


class AuditRegressions(unittest.TestCase):
    def test_non_blocking_input_waits_for_data_instead_of_failing(self):
        # Audit finding 7: a non-blocking input pipe with no data yet made the first read fail with EAGAIN,
        # and the program exited 3 although the input was still coming.
        read_end, write_end = os.pipe()
        os.set_blocking(read_end, False)
        try:
            proc = subprocess.Popen(command(["compare"]), stdin=read_end, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, cwd=ROOT, env=environment())
        finally:
            os.close(read_end)
        try:
            time.sleep(0.3)
            os.write(write_end, VALID[:40])
            time.sleep(0.1)
            os.write(write_end, VALID[40:])
        except BrokenPipeError:
            pass
        finally:
            os.close(write_end)
        try:
            out, err = proc.communicate(timeout=20)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()
        self.assertEqual((proc.returncode, out, err), (0, expected("COMPATIBLE", []), b""))


if __name__ == "__main__":
    unittest.main()
