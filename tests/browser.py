"""Run browser-level checks with Chrome using an isolated temporary profile."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
html = (root / "index.html").read_text(encoding="utf-8")
probe = """
<script>
try {
  function check(condition, message) { if (!condition) throw Error(message); }
  const visible = () => document.querySelectorAll('.page:not(.hidden)').length;
  const input = document.querySelector('#q');
  check(visible() === 24, 'Initial chapter count');
  input.value = 'rebase'; input.dispatchEvent(new Event('input'));
  check(visible() > 0 && visible() < 24, 'Search filters chapters');
  input.value = 'zz-nonexistent-88999'; input.dispatchEvent(new Event('input'));
  check(visible() === 0 && !document.querySelector('#empty-state').classList.contains('hidden'), 'Empty state');
  document.querySelector('#clear').click();
  check(visible() === 24, 'Clear search');
  document.querySelector('#p01 .study-controls button').click();
  document.querySelector('#favorites').click();
  check(visible() === 1 && !document.querySelector('#p01').classList.contains('hidden'), 'Bookmark filter');
  document.querySelector('#clear').click();
  document.querySelector('#p01 .study-controls button:nth-child(2)').click();
  check(document.querySelector('#progress').value === 1, 'Progress counter');
  check(JSON.parse(localStorage.getItem('githubcheatsheet-fa:study:v1')).done.includes('p01'), 'Persisted progress');
  const darkBefore = document.body.classList.contains('dark');
  document.querySelector('#theme').click();
  check(document.body.classList.contains('dark') !== darkBefore, 'Theme switch');
  document.body.setAttribute('data-test-result', 'passed');
} catch (error) {
  document.body.setAttribute('data-test-result', 'failed');
  document.body.setAttribute('data-test-error', String(error));
}
</script>
"""
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)
    test = path / "test.html"
    test.write_text(html.replace("</body>", probe + "</body>"), encoding="utf-8")
    result = subprocess.run(
        ["google-chrome", "--headless", "--no-sandbox", "--disable-dev-shm-usage",
         "--no-first-run", f"--user-data-dir={path / 'profile'}", "--dump-dom", test.as_uri()],
        check=True, capture_output=True, text=True, timeout=60,
    )
    if 'data-test-result="passed"' not in result.stdout:
        import re
        error = re.search(r'data-test-error="([^"]*)"', result.stdout)
        raise AssertionError(error.group(1) if error else "Browser probe did not complete")
print("OK: browser search, empty state, bookmark filter, progress, persistence and theme.")
