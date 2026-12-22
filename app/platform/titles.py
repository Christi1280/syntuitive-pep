from .core import portal


@portal.app_template_filter("educational")
def title(paper):
    prefix = f"Grade {paper['grade']} {paper['subject'].replace('-', ' ').title()}"
    if paper.get("resource"):
        return paper["title"]
    if paper.get("id") == "demo-garden":
        return prefix + " — Area"
    return prefix + " Practice Test 1"
