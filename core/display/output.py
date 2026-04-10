def _sep(title: str, width: int = 60) -> str:  
    return f"\n{'=' * width}\n  {title}\n{'=' * width}"  

def display_results(  
    identifier: str,  
    index: dict[str, list[dict]],  
    macro_hits: list[dict],  
    blast_radius: list[dict] | None = None,  
    grep_usages: list[dict] | None = None,  
) -> None:  
    found = False  
  
    for hit in macro_hits:  
        print(_sep(f"MACRO  [{hit['file']}:{hit['line']}]"))  
        print(hit['text'])  
        found = True  
  
    for entry in index.get(identifier, []):  
        print(_sep(f"{entry['kind'].upper()}  [{entry['file']}:{entry['line']}]"))  
        print(entry['code'])  
        found = True  
  
    if blast_radius is not None:  
        count = len(blast_radius)  
        print(_sep(f"BLAST RADIUS — {count} AST reference(s)"))  
        for ref in blast_radius:  
            print(f"  {ref['file']}:{ref['line']}  ({ref['context']})")  
        found = True  
  
    if grep_usages is not None:  
        limit = 30  
        print(_sep(f"GREP USAGES — {len(grep_usages)} occurrence(s)"))  
        for usage in grep_usages[:limit]:  
            print(f"  {usage['file']}:{usage['line']}")  
            print(f"    {usage['text'][:120]}")  
        if len(grep_usages) > limit:  
            print(f"  ... and {len(grep_usages) - limit} more")  
        found = True  
  
    if not found:  
        print(f"No definition or references found for '{identifier}'.")  
  