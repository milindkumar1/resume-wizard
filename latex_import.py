"""Import and reorder common resumeItem lists without rewriting the template."""
import re
from ranking import rank_scores, order

ITEM = re.compile(r"(?m)^[ \t]*\\resumeItem[ \t]*\{")
BOUNDARY = re.compile(r"\\(?:resumeItemListEnd|resumeItemListStart|resumeSubheading|section)\b")

def spans(source):
    found = []
    end = 0
    for match in ITEM.finditer(source):
        if match.start() < end:
            continue
        depth = 1
        i = match.end()
        while i < len(source) and depth:
            if source[i] == "\\":
                i += 2
                continue
            if source[i] == "%":
                raise ValueError("Comments inside resumeItem are not supported")
            if source[i] == "{":
                depth += 1
            elif source[i] == "}":
                depth -= 1
            i += 1
        if depth:
            raise ValueError("Unbalanced resumeItem")
        end = i
        found.append((match.start(), i, source[match.end():i-1]))
    if not found or len(found) > 250:
        raise ValueError("Expected 1–250 resumeItem entries")
    return found

def plain(text):
    text = re.sub(r"\\([%&#_$])", r"\1", text)
    text = re.sub(r"\\[a-zA-Z]+\b", "", text)
    return text.replace("{", "").replace("}", "").strip()

def groups(source):
    result = []
    for item in spans(source):
        if not result or BOUNDARY.search(source[result[-1][-1][1]:item[0]]) or source[result[-1][-1][1]:item[0]].strip():
            result.append([])
        result[-1].append(item)
    return result

def import_resume(source):
    return {"name": "Imported resume", "sections": {
        f"Experience group {i+1}": [plain(item[2]) for item in group]
        for i, group in enumerate(groups(source))}}

def tailor_template(source, job, method="lexical", model=None, scores=None):
    replacements = []
    offset = 0
    for group in groups(source):
        group_scores = scores[offset:offset+len(group)] if scores is not None else rank_scores([plain(item[2]) for item in group], job, method, model)
        offset += len(group)
        ranked = [group[i] for i in order(group_scores)]
        for target, item in zip(group, ranked):
            replacements.append((target[0], target[1], source[item[0]:item[1]]))
    for start, end, value in reversed(replacements):
        source = source[:start] + value + source[end:]
    return source
