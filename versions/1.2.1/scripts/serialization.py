"""Deterministic YAML with quoted regular expressions, no anchors or duplicate keys."""
try:
    import yaml
except ImportError:
    raise SystemExit("PyYAML is required. Activate a virtual environment and run python3 -m pip install -r requirements.txt.")


class _Dumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True

    def increase_indent(self, flow=False, indentless=False):
        return super().increase_indent(flow, False)


def _string(dumper, value):
    style = "'" if value.startswith("(?i)") else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


_Dumper.add_representer(str, _string)


def as_yaml(data) -> str:
    return yaml.dump(data, Dumper=_Dumper, allow_unicode=True, sort_keys=False, width=4096)


class _Loader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        keys = set()
        for key, _ in node.value:
            name = self.construct_object(key, deep=deep)
            if name in keys or name == "<<":
                raise ValueError(f"duplicate or merged YAML key at line {key.start_mark.line + 1}")
            keys.add(name)
        return super().construct_mapping(node, deep=deep)


def load_yaml(text: str):
    return yaml.load(text, Loader=_Loader)
