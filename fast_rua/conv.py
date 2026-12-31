import json

from tinker_cookbook import renderers, tokenizer_utils
from tinker_cookbook.third_party import openai_compat as oc

TOK = tokenizer_utils.get_tokenizer("thinkingmachines/Inkling-2-Mini")
R = renderers.get_renderer("tml_v0", TOK)


def to_messages(messages, tools, root=""):
    msgs = []
    for m in messages:
        m = {k: v for k, v in m.items() if k in ("role", "content", "tool_calls", "tool_call_id", "name")}
        if m.get("tool_calls"):
            m["tool_calls"] = [{"id": c.get("id"), "type": "function", "function": {"name": c["function"]["name"], "arguments":
                                c["function"]["arguments"] if isinstance(c["function"]["arguments"], str) else json.dumps(c["function"]["arguments"])}}
                               for c in m["tool_calls"]]
        if isinstance(m["content"], list):
            m["content"] = [{"type": "image_url", "image_url": {"url": root + p["image"]}} if p["type"] == "image" else
                            {k: v for k, v in p.items() if not k.startswith("_")} for p in m["content"]]
        msgs.append(m)
    msgs = oc.openai_messages_to_tinker(msgs)
    return R.create_conversation_prefix_with_tools(oc.openai_tools_to_tinker(tools), msgs[0]["content"]) + msgs[1:]

