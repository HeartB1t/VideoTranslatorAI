"""Which models cannot switch reasoning off, from real /api/show answers."""

import unittest
from unittest import mock

import requests

from videotranslator.ollama_runtime import _ollama_thinking_only

CAPABILITIES = ["completion", "tools", "thinking"]
# Tail of the qwen3:4b template (Thinking-2507): <think> is always opened.
TEMPLATE_4B = """{{ if (and $.IsThinkSet (and .Thinking (or $last (gt $i $lastUserIdx)))) -}}
<think>{{ .Thinking }}</think>
{{ end -}}
{{- if and (ne .Role "assistant") $last }}<|im_start|>assistant
<think>
{{ end }}
{{- end }}"""
# Tail of the qwen3:8b template: an empty block when think is false.
TEMPLATE_8B = """{{ if (and $.IsThinkSet (and .Thinking (or $last (gt $i $lastUserIdx)))) -}}
<think>{{ .Thinking }}</think>
{{ end -}}
{{- if and (ne .Role "assistant") $last }}<|im_start|>assistant
{{ if and $.IsThinkSet (not $.Think) -}}
<think>

</think>

{{ end -}}
{{ end }}
{{- end }}"""
# From qwen3:4b-instruct: Jinja, <think> only for past turns, no modes listed.
TEMPLATE_4B_INSTRUCT = """{{- '<|im_start|>' + message.role + '\\n<think>\\n' + reasoning_content.strip('\\n') + '\\n</think>\\n\\n' }}
{%- if add_generation_prompt %}
    {{- '<|im_start|>assistant\\n' }}
{%- endif %}"""


class ThinkingOnlyTests(unittest.TestCase):
    def _check(self, info, status=200):
        response = requests.Response()
        response.status_code = status
        response.json = lambda: info
        with mock.patch("requests.post", return_value=response) as post:
            result = _ollama_thinking_only("http://localhost:11434", "qwen3:4b")
        self.assertEqual(post.call_args.args[0], "http://127.0.0.1:11434/api/show")
        return result

    def test_modes_listed_by_the_daemon(self):
        def info(values):
            return {"capabilities": CAPABILITIES, "thinking": {"values": values, "default": True}}
        self.assertTrue(self._check(info([True])))
        self.assertFalse(self._check(info([False, True])))
        self.assertFalse(self._check(info([])))

    def test_older_daemon_is_read_off_the_template(self):
        self.assertTrue(self._check({"capabilities": CAPABILITIES, "template": TEMPLATE_4B}))
        self.assertFalse(self._check({"capabilities": CAPABILITIES, "template": TEMPLATE_8B}))
        # Usual Jinja order: the empty block first, the open tag in the else.
        self.assertFalse(self._check({"template": (
            "{% if enable_thinking is false %}{{ '<think>\\n\\n</think>\\n\\n' }}"
            "{% else %}{{ '<think>\\n' }}{% endif %}")}))
        self.assertFalse(self._check({"capabilities": CAPABILITIES, "template": "{{ .Prompt }}"}))
        self.assertFalse(self._check({"capabilities": CAPABILITIES, "template": TEMPLATE_4B_INSTRUCT}))

    def test_unknown_model_or_daemon_down_is_false(self):
        self.assertFalse(self._check({"error": "model not found"}, status=404))
        self.assertFalse(self._check([]))
        with mock.patch("requests.post", side_effect=requests.ConnectionError("refused")):
            self.assertFalse(_ollama_thinking_only("http://localhost:11434", "x"))


if __name__ == "__main__":
    unittest.main()
