from claim_checker.analysis import check_verdict, count_study_types
from claim_checker.models import Draft, Record
from claim_checker.pubmed import parse_records

XML = """<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>1</PMID><Article>
<Journal><JournalIssue><PubDate><Year>2020</Year></PubDate></JournalIssue></Journal>
<ArticleTitle>Creatine and <i>memory</i></ArticleTitle>
<Abstract><AbstractText Label="A">Part one.</AbstractText><AbstractText>Part two.</AbstractText></Abstract>
<PublicationTypeList><PublicationType>Journal Article</PublicationType>
<PublicationType>Randomized Controlled Trial</PublicationType></PublicationTypeList>
</Article></MedlineCitation></PubmedArticle></PubmedArticleSet>"""


def rec(pmid, *types):
    return Record(pmid=pmid, title="t", pub_types=list(types))


def draft(label="Mixed", confidence="moderate", citations=("1",)):
    return Draft(label=label, confidence=confidence, summary="s", citations=list(citations))


def test_parse_records():
    (r,) = parse_records(XML)
    assert r.pmid == "1" and r.year == "2020"
    assert r.title == "Creatine and memory"
    assert r.abstract == "Part one. Part two."
    assert r.pub_types == ["Journal Article", "Randomized Controlled Trial"]


def test_count_ignores_journal_article():
    records = [rec("1", "Journal Article", "Meta-Analysis"), rec("2", "Journal Article", "Case Reports"),
               rec("3", "Journal Article", "Case Reports")]
    assert count_study_types(records) == {"Case Reports": 2, "Meta-Analysis": 1}


def test_passes_when_consistent():
    assert check_verdict(draft(), [rec("1", "Randomized Controlled Trial")]) == []


def test_rejects_unretrieved_pmid():
    reasons = check_verdict(draft(citations=("1", "99")), [rec("1", "Meta-Analysis")])
    assert any("99" in r for r in reasons)


def test_rejects_supported_without_strong_studies():
    reasons = check_verdict(draft(label="Supported"), [rec("1", "Case Reports")])
    assert any("rests on no meta-analyses" in r for r in reasons)


def test_rejects_high_confidence_with_few_strong_studies():
    reasons = check_verdict(draft(confidence="high"), [rec("1", "Meta-Analysis")])
    assert any("Confidence high" in r for r in reasons)


def test_rejects_missing_citations():
    reasons = check_verdict(draft(citations=()), [rec("1", "Meta-Analysis")])
    assert any("no citations" in r for r in reasons)


def test_insufficient_without_citations_passes():
    assert check_verdict(draft(label="Insufficient", confidence="low", citations=()), []) == []


def test_strictness_strong_types():
    clinical = [rec("1", "Clinical Trial")]
    assert any("rests on no" in r for r in check_verdict(draft(label="Supported"), clinical))
    assert check_verdict(draft(label="Supported"), clinical, "lenient") == []
    rct = [rec("1", "Randomized Controlled Trial")]
    assert check_verdict(draft(label="Supported"), rct, "standard") == []
    assert any("rests on no" in r for r in check_verdict(draft(label="Supported"), rct, "strict"))


def test_strictness_high_confidence_threshold():
    two = [rec("1", "Meta-Analysis"), rec("2", "Systematic Review")]
    three = two + [rec("3", "Meta-Analysis")]
    d = draft(confidence="high", citations=("1",))
    assert check_verdict(d, two, "lenient") == []
    assert any("at least 3" in r for r in check_verdict(d, two, "standard"))
    assert check_verdict(d, three, "strict") == []
    assert any("at least 2" in r for r in check_verdict(d, [rec("1", "Meta-Analysis")], "lenient"))
