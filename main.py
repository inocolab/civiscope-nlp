from libs.analysis.quantitative_analyser import QuantitativeAnalyser


def run_quantitative_analyser():
    data = [
        "Clôtures - textes abscons. Les textes, arrêtés ou présentation, sont tout aussi abscons l'un que l'autre. On ne voit pas plus après lecture où est la vraie finalité. Le fait que le conseil de la chasse et de la faune sauvage soit le seul organisme officiellement consulté et qu'il ait donné un avis favorable à l'unanimité laisse le citoyen non chasseur, la majorité, plus que suspicieux. "
    ]
    quantitative_analyser: QuantitativeAnalyser = QuantitativeAnalyser()
    quantitative_analysis_response = quantitative_analyser(data)


if __name__ == "__main__":
    # run_qualitative_analyser()
    run_quantitative_analyser()
