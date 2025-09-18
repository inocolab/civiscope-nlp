from common.libs.schemas.get_results_response import (
    GetResults,
    Parts,
    Results,
    StateProcess,
)


def test_get_results():
    parts = Parts(title="Part 1", content="Content 1")
    results = Results(title="Result 1", contents=[parts])
    get_results = GetResults(
        fileName="test_file",
        date=1234567890,
        results=[results],
        state=StateProcess.process,
    )

    assert get_results.fileName == "test_file"
    assert get_results.date == 1234567890
    assert len(get_results.results) == 1
    assert get_results.results[0].title == "Result 1"
    assert len(get_results.results[0].contents) == 1
    assert get_results.results[0].contents[0].title == "Part 1"
    assert get_results.results[0].contents[0].content == "Content 1"
    assert get_results.state == StateProcess.process
