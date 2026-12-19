"""Run the actual browser scale helper in Node when available."""
from pathlib import Path
import shutil
import subprocess
import unittest


class ChartScales(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node is optional for offline builds')
    def test_reading_domains(self):
        helper = Path(__file__).resolve().parents[1] / 'Interface/scales.js'
        checks = """
        const assert = require('node:assert/strict');
        assert.equal(readingScale([null,undefined,NaN,Infinity]), null);
        const high = readingScale([null,10000,10002]);
        assert.ok(high.low > 9999 && high.high < 10003);
        assert.ok(high.ratio(10002) - high.ratio(10000) > .85);
        for(const values of [[0],[2],[1e-8,1.01e-8],[.001,.002],
                             [60000,60000.001],[-7,-2],[0,1,1000000]]){
          const scale = readingScale(values,values[0]<0);
          for(const value of values){
            assert.ok(scale.ratio(value)>=0 && scale.ratio(value)<=1);
          }
          const labels=Array.from({length:6},(_,i)=>scale.tick(i/5));
          assert.equal(new Set(labels).size,6);
          assert.ok(labels.every(label=>Number.isFinite(Number(label))));
        }
        assert.equal(readingScale([0,10]).low,0);
        assert.ok(readingScale([0],true).low<0);
        """
        subprocess.run(['node', '-e', helper.read_text() + checks], check=True)
