"""Chapter texts. Numbers in {braces} are filled from the data at build time (see numbers in 10_build_site.py),
so the prose always matches the charts. Each section is one sticky chart with text steps that scroll over it;
each step names the series to highlight."""

CHAPTERS = [{'slug': 'what-is-ib',
  'q': 'What is IB, and how has the field evolved?',
  'title': 'A field that grew up and spread out',
  'lede': 'International business started as a handful of papers a year in one journal. It now fills seven journals, about {per_year_now} '
          'papers a year, and its centre of gravity has moved from trade and finance to institutions, politics and the firm.',
  'stats': [['{n_ib}', 'IB papers since 1970'], ['7', 'IB journals'], ['{share_other_now}', 'of recent IB papers appear outside them']],
  'sections': [{'chart': 'growth',
                'title': 'IB papers per year',
                'caption': 'Research papers only. {partial} is a partial year.',
                'steps': [{'hl': ['IB journals'],
                           'text': 'In the late 1970s, IB research meant JIBS and Management International Review: about {per_year_1975} '
                                   'papers a year in our data.'},
                          {'hl': ['IB journals'],
                           'text': 'Then the outlets multiplied. In our data International Business Review starts in 1993, the Journal of '
                                   'World Business in 1997 (it was the Columbia Journal of World Business before), the Journal of '
                                   'International Management in 1998, the Global Strategy Journal in 2011 and the Journal of International '
                                   'Business Policy in 2018.'},
                          {'hl': ['Other journals'],
                           'text': 'IB research also appears outside these journals. Papers in SMJ, AMJ, JMS, AER and the others whose '
                                   'closest neighbours are mostly IB papers make up {share_other_now} of IB papers in 2020 to 2024.'}]},
               {'chart': 'areas',
                'title': 'Share of IB papers in each broad area',
                'caption': 'Five-year windows. Areas are groups of the 50 topics on the map.',
                'steps': [{'hl': ['International finance and investment', 'Trade and development'],
                           'text': 'In the 1970s, about {fin_trade_1975} of IB papers dealt with international finance, investment or '
                                   'trade. By 2020 to 2024 that share was {fin_trade_2020}.'},
                          {'hl': ['Institutions, politics and governance'],
                           'text': 'The largest gain went to institutions, politics and governance: from {inst_1990} of papers in the '
                                   'early 1990s to {inst_2020} in 2020 to 2024.'},
                          {'hl': ['Sustainability and CSR', 'Global disruption'],
                           'text': 'Two newer areas appear only recently: sustainability and CSR ({sus_2020} of papers in 2020 to 2024) '
                                   'and work on the pandemic and global disruption.'},
                          {'hl': ['Internationalization and MNE strategy'],
                           'text': 'Through all of this, the study of internationalization and the multinational firm remains the core of '
                                   'the field, with about a third of all papers.'}]}]},
 {'slug': 'theories',
  'q': 'Which theories does IB use?',
  'title': 'The rise of institutional theory',
  'lede': "IB's founding theories, internalization and the eclectic paradigm, never disappeared, but they were overtaken. Since the "
          'mid-2000s institutional theory has been the theory IB papers name most, and two thirds of IB abstracts still name no theory at '
          'all.',
  'stats': [['{inst_now}', 'of IB papers in 2020 to 2024 name institutional theory'],
            ['{any_theory_now}', 'name at least one of {n_theories} theories']],
  'sections': [{'chart': 'theory_any',
                'title': 'Share of IB papers that name at least one theory',
                'caption': 'Title and abstract searched for {n_theories} theories; the dictionary is on the Method page.',
                'steps': [{'hl': ['Names a theory'],
                           'text': 'Before 1990, almost no IB abstract named a theory. Part of this is a change in how abstracts are '
                                   'written: early abstracts are short and descriptive.'},
                          {'hl': ['Names a theory'],
                           'text': 'The share rose steadily to {any_theory_now} in 2020 to 2024. Two thirds of IB papers still describe '
                                   'their contribution without naming any of these theories.'}]},
               {'chart': 'theories',
                'title': 'Share of IB papers that name each theory',
                'caption': 'Five-year windows. A paper can name several theories.',
                'steps': [{'hl': ['Internalization and transaction costs', 'Eclectic paradigm (OLI)'],
                           'text': 'Internalization and transaction cost theory, the core of the theory of the multinational, has held '
                                   "steady at about {intl_now} of papers. Dunning's eclectic paradigm is named in under one percent."},
                          {'hl': ['Institutional theory'],
                           'text': 'Institutional theory went from almost nothing in the 1990s to {inst_now} of papers in 2020 to 2024, '
                                   'more than any other theory since the mid-2000s.'},
                          {'hl': ['Stakeholder theory and legitimacy', 'Dynamic capabilities'],
                           'text': 'Legitimacy and stakeholder arguments ({legit_now}) and dynamic capabilities ({dyncap_now}) are the '
                                   'other risers, in line with the growth of CSR and nonmarket topics.'},
                          {'hl': ['Resource-based view', 'Knowledge-based view and learning'],
                           'text': 'The resource-based view and knowledge-based arguments arrived in the 1990s and have stayed at a few '
                                   'percent each since.'}]}]},
 {'slug': 'rising-and-fading',
  'q': 'Which topics are rising, and which are fading?',
  'title': 'Joint ventures out, politics in',
  'lede': 'Comparing 1995 to 2004 with 2015 to 2024, the topics that defined IB in the 1990s have shrunk sharply, while work on politics, '
          'CSR, entrepreneurship and capabilities has grown several times over.',
  'stats': [['{ijv_early}', 'of IB papers on international joint ventures, 1995 to 2004'],
            ['{ijv_late}', 'in 2015 to 2024'],
            ['{nm_ratio}', 'growth in nonmarket and political strategy']],
  'sections': [{'chart': 'dumbbell',
                'title': 'Share of IB papers, 1995 to 2004 and 2015 to 2024',
                'caption': 'The six largest declines and the six largest gains among the 50 topics.',
                'steps': [{'hl': ['fall'],
                           'text': 'International joint ventures, cross-cultural management and global strategy were among the largest '
                                   'topics of the 1990s. Each now accounts for a small fraction of what it did.'},
                          {'hl': ['rise'],
                           'text': 'The biggest gains went to born globals, CSR in host countries, nonmarket and political strategy, '
                                   'entrepreneurship across countries and dynamic capabilities.'},
                          {'hl': ['all'], 'text': 'Every topic\'s full history is in <a href="/explore/topics/">Topic lifecycles</a>.'}]}]},
 {'slug': 'who-does-ib',
  'q': 'Who does IB?',
  'title': 'From an American field to a global one',
  'lede': 'In the late 1970s almost every IB author worked in North America. Today most work in Europe or Asia, and most papers are '
          'written by teams spanning several countries.',
  'stats': [['{na_1975}', 'of IB authorship in North America, late 1970s'],
            ['{na_2020}', 'in 2020 to 2024'],
            ['{cross_2020}', 'of recent papers have co-authors in more than one country']],
  'sections': [{'chart': 'geo',
                'title': 'Where IB authors work',
                'caption': "Share of authorship by the region of the author's institution, each paper's authors counted fractionally.",
                'steps': [{'hl': ['North America'],
                           'text': 'North American institutions accounted for {na_1975} of IB authorship in the late 1970s and {na_2020} '
                                   'in 2020 to 2024.'},
                          {'hl': ['Europe'], 'text': 'Europe is now the largest home of IB research, with {eu_2020} of authorship.'},
                          {'hl': ['East Asia', 'Oceania'],
                           'text': 'East Asia grew from almost nothing to {ea_2020}, and Australia and New Zealand to {oc_2020}.'}]},
               {'chart': 'collab',
                'title': 'Papers with co-authors in more than one country',
                'caption': 'Among papers with at least one affiliation recorded.',
                'steps': [{'hl': ['Cross-country co-authorship'],
                           'text': 'In the late 1970s, {cross_1975} of IB papers had co-authors in different countries. In 2020 to 2024, '
                                   '{cross_2020} did. The average team grew from {team_1975} to {team_2020} authors.'}]}]},
 {'slug': 'absorbed-into-strategy',
  'q': 'Is IB being absorbed into strategy?',
  'title': 'Close to strategy, but not absorbed',
  'lede': 'IB moved steadily towards strategic management through the 1990s, in what it studied and in what it cited. Since the mid-2000s '
          'the movement has reversed: IB papers cite strategy less and their own journals more.',
  'stats': [['{smj_cite_peak}', 'of IB references went to strategy journals at the peak, 2000 to 2004'],
            ['{smj_cite_now}', 'in 2020 to 2024'],
            ['{self_cite_now}', 'of IB references now go to IB journals']],
  'sections': [{'chart': 'drift',
                'title': "How alike IB papers and each field's flagship journal read",
                'caption': 'Cosine similarity between the average IB-journal paper and the average paper of each journal in the same five '
                           'years. Two random halves of one journal score about 0.998.',
                'steps': [{'hl': ['SMJ'],
                           'text': 'In the early 1980s, the average IB paper and the average SMJ paper scored {smj_sim_1980} on this '
                                   'similarity measure.'},
                          {'hl': ['SMJ'], 'text': 'By the late 1990s they had converged to {smj_sim_1995}.'},
                          {'hl': ['SMJ'],
                           'text': 'Since 2010 the two have drifted slightly apart again, to {smj_sim_2020} in 2020 to 2024. The pattern '
                                   'is the same with JIBS alone.'}]},
               {'chart': 'cites',
                'title': "Where IB-journal papers' references go",
                'caption': 'Share of references to the 21 journals in our data. About 40% of all references point to these journals.',
                'steps': [{'hl': ['Strategy (SMJ, Strategy Science)'],
                           'text': 'Citations tell the same story. In the early 1980s almost no IB reference went to SMJ. By 2000 to 2004, '
                                   '{smj_cite_peak} did.'},
                          {'hl': ['Strategy (SMJ, Strategy Science)'], 'text': 'Since then the share has fallen back to {smj_cite_now}.'},
                          {'hl': ['IB journals'],
                           'text': 'Meanwhile IB cites itself more: {self_cite_1990} of references went to IB journals in the early 1990s, '
                                   '{self_cite_now} in 2020 to 2024. A field being absorbed would do the opposite.'}]},
               {'chart': 'smjcites',
                'title': "Share of SMJ papers' references that go to IB journals",
                'caption': 'References to the 21 journals in our data.',
                'steps': [{'hl': ['SMJ citing IB journals'],
                           'text': "The traffic was never balanced. At its peak in 2000 to 2004, {smj_to_ib_peak} of SMJ's references to "
                                   'these journals went to IB journals; in 2020 to 2024, {smj_to_ib_now}.'}]}]},
 {'slug': 'parent-disciplines',
  'q': 'Does IB still borrow from its parent disciplines?',
  'title': 'From economics to management',
  'lede': 'IB grew out of international economics and finance. Those roots have largely been cut: IB papers now read less like economics '
          'and cite economics, finance and marketing journals only rarely.',
  'stats': [['{fin_cite_1980}', 'of IB references went to the Journal of Finance in the early 1980s'],
            ['{fin_cite_now}', 'in 2020 to 2024']],
  'sections': [{'chart': 'drift',
                'title': "How alike IB papers and each field's flagship journal read",
                'caption': 'Same measure as in the previous chapter.',
                'steps': [{'hl': ['AER', 'JF'],
                           'text': 'IB has moved away from economics and finance in what it studies: similarity to the American Economic '
                                   'Review fell from {aer_sim_1980} to {aer_sim_2020}.'},
                          {'hl': ['JM'],
                           'text': 'Marketing stayed close until the early 2000s, then dropped as international marketing moved to its own '
                                   'journals.'},
                          {'hl': ['JAP'],
                           'text': 'The one discipline IB has moved towards is organizational behaviour, through work on expatriates, '
                                   'teams, culture and leadership.'}]},
               {'chart': 'cites',
                'title': "Where IB-journal papers' references go",
                'caption': 'Share of references to the 21 journals in our data.',
                'steps': [{'hl': ['Finance', 'Economics'],
                           'text': 'In the early 1980s, {fin_cite_1980} of IB references went to the Journal of Finance and '
                                   '{aer_cite_1980} to the AER. Today each gets about one percent.'},
                          {'hl': ['Marketing'],
                           'text': 'The Journal of Marketing peaked at {jm_cite_peak} of IB references in the late 1980s and has fallen to '
                                   '{jm_cite_now}.'},
                          {'hl': ['Other management'],
                           'text': 'Their place was taken by management: AMJ, AMR, Organization Science, JMS and the rest account for '
                                   'between a quarter and a third of IB references.'}]}]}]
