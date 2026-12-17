"""Count system instruction tokens with the GPT-OSS tokenizer."""
import argparse
import json
from tokenizers import Tokenizer
from live import BASELINE, CANDIDATE

parser = argparse.ArgumentParser()
parser.add_argument("tokenizer_json")
args = parser.parse_args()
tokenizer = Tokenizer.from_file(args.tokenizer_json)
print(json.dumps({name: len(tokenizer.encode(value, add_special_tokens=False).ids)
                  for name, value in (("baseline_system_tokens", BASELINE),
                                      ("candidate_system_tokens", CANDIDATE))}, indent=2))
