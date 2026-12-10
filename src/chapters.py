"""Chapter texts. Numbers in {braces} are filled from the data at build time (see numbers in 10_build_site.py),
so the prose always matches the charts. Each section is one sticky chart; the text of each step appears
below the chart, like a subtitle, as the reader scrolls. Each step names the series to highlight."""

CHAPTERS = [{'slug': 'what-is-ib',
  'q': 'What is IB, and how has the field evolved?',
  'title': 'How the field has grown',
  'lede': 'The number of IB papers has grown from about {per_year_1975} a year in the late 1970s to about {per_year_now} a year, across '
          'seven IB journals and fourteen neighbouring journals. This chapter shows how the field grew, where else its papers appear, '
          'and which papers it builds on.',
  'stats': [['{n_ib}', 'IB papers since 1970'], ['7', 'IB journals'], ['{share_other_now}', 'of recent IB papers appear outside them']],
  'sections': [{'chart': 'growth',
                'q': 'How much IB research is there?',
                'title': 'IB papers per year',
                'caption': 'Research papers only. {partial} is a partial year.',
                'steps': [{'hl': ['JIBS', 'MIR'],
                           'text': 'From 1975 to 1979 there were about {per_year_1975} IB papers a year in our data, mostly in JIBS and '
                                   'Management International Review.'},
                          {'hl': ['launches'],
                           'text': 'Then the outlets multiplied. In our data International Business Review starts in 1993, the Journal of '
                                   'World Business in 1997 (it was the Columbia Journal of World Business before), the Journal of '
                                   'International Management in 1998, the Global Strategy Journal in 2011 and the Journal of International '
                                   'Business Policy in 2018.'},
                          {'hl': ['Other journals'],
                           'text': 'IB research also appears outside these journals. Papers in SMJ, AMJ, JMS, AER and the others whose '
                                   'closest neighbours are mostly IB papers make up {share_other_now} of IB papers in 2020 to 2024.'}]},
               {'chart': 'outside',
                'q': 'Where else is IB research published?',
                'title': 'Share of each journal\'s papers that are IB papers',
                'caption': 'Five-year windows; windows with fewer than 30 papers in a journal are left out. IB papers outside the IB '
                           'journals are papers whose closest neighbours are mostly IB papers and that use IB terms.',
                'steps': [{'hl': [],
                           'text': 'IB research is not confined to the seven IB journals. Each line shows what share of a neighbouring '
                                   'journal\'s papers count as IB papers.'},
                          {'hl': ['SMJ'],
                           'text': 'In the Strategic Management Journal the share peaked at {smj_ib_peak} in {smj_ib_peak_w} and was '
                                   '{smj_ib_now} in 2020 to 2024.'},
                          {'hl': ['JMS', 'AMJ'],
                           'text': 'The Journal of Management Studies published the most IB work among general management journals in '
                                   'recent years: up to {jms_ib_peak} of its papers, {jms_ib_now} in 2020 to 2024. In AMJ the share '
                                   'peaked at {amj_ib_peak} and was {amj_ib_now} in 2020 to 2024.'},
                          {'hl': ['AER', 'JM'],
                           'text': 'In the American Economic Review IB papers have been a steady small share ({aer_ib_now} in 2020 to '
                                   '2024). In the Journal of Marketing the share fell from a peak of {jm_ib_peak} to {jm_ib_now}.'}]},
               {'chart': 'canon',
                'q': 'Which papers does the field build on?',
                'title': 'Most cited IB papers, by decade of publication',
                'caption': 'Citations counted only from other IB papers on the map ({n_cite_links} citation links in total), '
                           'so the ranking reflects use within IB research. Colours show the paper\'s area on the map. Click a '
                           'bar to open the paper.',
                'steps': [{'hl': [],
                           'text': 'Counting only citations from other IB papers shows which work the field itself builds on.'},
                          {'hl': ['1970s'],
                           'text': 'The most cited IB paper is {canon_top}, cited by {canon_top_n} IB papers.'},
                          {'hl': ['1980s', '1990s'],
                           'text': 'From the 1980s, {canon_1980} leads with {canon_1980_n} citations; from the 1990s, {canon_1990} '
                                   'with {canon_1990_n}.'},
                          {'hl': ['2000s', '2010s'],
                           'text': 'Among more recent papers, {canon_2000} ({canon_2000_n}) and {canon_2010} ({canon_2010_n}) are '
                                   'the most cited. Recent papers have had less time to collect citations.'}]}]},
 {'slug': 'theories',
  'q': 'Which theories does IB use?',
  'title': 'Theories named in IB papers',
  'lede': 'The share of IB papers that name a theory in their title or abstract has risen from almost none before 1990 to about a third. '
          'Institutional theory is the theory named most often since the mid-2000s; internalization and transaction cost theory has '
          'remained steady.',
  'stats': [['{inst_now}', 'of IB papers in 2020 to 2024 name institutional theory'],
            ['{any_theory_now}', 'name at least one of {n_theories} theories']],
  'sections': [{'chart': 'theory_any',
                'q': 'How often do IB papers name a theory?',
                'title': 'Share of IB papers that name at least one theory',
                'caption': 'Title and abstract searched for {n_theories} theories; the dictionary is on the Method page.',
                'steps': [{'hl': ['Names a theory'],
                           'text': 'Before 1990, almost no IB abstract named a theory. Part of this is a change in how abstracts are '
                                   'written: early abstracts are short and descriptive.'},
                          {'hl': ['Names a theory'],
                           'text': 'The share rose steadily to {any_theory_now} in 2020 to 2024. Two thirds of IB papers still describe '
                                   'their contribution without naming any of these theories.'}]},
               {'chart': 'theories',
                'q': 'Which theories rose and fell?',
                'title': 'Share of IB papers that name each theory',
                'caption': 'Five-year windows. A paper can name several theories.',
                'steps': [{'hl': ['Internalization and transaction costs', 'Eclectic paradigm (OLI)'],
                           'text': 'Internalization and transaction cost theory, central to the theory of the multinational, is named in '
                                   "about {intl_now} of papers in 2020 to 2024, a share that has changed little since the 1990s. Dunning's "
                                   'eclectic paradigm is named in under one percent.'},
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
  'title': 'How topics have changed',
  'lede': 'Comparing 1995 to 2004 with 2015 to 2024, the share of IB papers on international joint ventures, cross-cultural management and '
          'global strategy has fallen, and the share on nonmarket strategy, CSR, entrepreneurship and capabilities has risen.',
  'stats': [['{ijv_early}', 'of IB papers on international joint ventures, 1995 to 2004'],
            ['{ijv_late}', 'in 2015 to 2024'],
            ['{nm_ratio}', 'growth in nonmarket and political strategy']],
  'sections': [{'chart': 'dumbbell',
                'q': 'Which topics grew, and which shrank?',
                'title': 'Share of IB papers, 1995 to 2004 and 2015 to 2024',
                'caption': 'The six largest declines and the six largest gains among the 50 topics.',
                'steps': [{'hl': ['fall'],
                           'text': 'International joint ventures, cross-cultural management and global strategy were among the largest '
                                   'topics in 1995 to 2004. Their shares in 2015 to 2024 are much smaller.'},
                          {'hl': ['rise'],
                           'text': 'The largest increases are in born globals, CSR in host countries, nonmarket and political strategy, '
                                   'entrepreneurship across countries and dynamic capabilities.'},
                          {'hl': ['all'], 'text': 'Every topic\'s full history is in <a href="/explore/topics/">Topic lifecycles</a>.'}]}]},
 {'slug': 'who-does-ib',
  'q': 'Who does IB?',
  'title': 'Where IB authors work',
  'lede': 'In the late 1970s most IB authors worked at North American institutions. In 2020 to 2024 the largest share work in Europe, '
          'followed by North America and East Asia, and most papers have co-authors in more than one country.',
  'stats': [['{na_1975}', 'of IB authorship in North America, late 1970s'],
            ['{na_2020}', 'in 2020 to 2024'],
            ['{cross_2020}', 'of recent papers have co-authors in more than one country']],
  'sections': [{'chart': 'geo',
                'q': 'Where are IB authors based?',
                'title': 'Where IB authors work',
                'caption': "Share of authorship by the region of the author's institution, each paper's authors counted fractionally.",
                'steps': [{'hl': ['North America'],
                           'text': 'North American institutions accounted for {na_1975} of IB authorship in the late 1970s and {na_2020} '
                                   'in 2020 to 2024.'},
                          {'hl': ['Europe'], 'text': 'Europe is now the largest home of IB research, with {eu_2020} of authorship.'},
                          {'hl': ['East Asia', 'Oceania'],
                           'text': 'East Asia grew from almost nothing to {ea_2020}, and Australia and New Zealand to {oc_2020}.'}]},
               {'chart': 'collab',
                'q': 'How often do authors from different countries write together?',
                'title': 'Papers with co-authors in more than one country',
                'caption': 'Among papers with at least one affiliation recorded.',
                'steps': [{'hl': ['Cross-country co-authorship'],
                           'text': 'In the late 1970s, {cross_1975} of IB papers had co-authors in different countries. In 2020 to 2024, '
                                   '{cross_2020} did. The average team grew from {team_1975} to {team_2020} authors.'}]}]},
 {'slug': 'neighbouring-fields',
  'q': 'How close is IB to its neighbouring fields?',
  'title': 'IB and its neighbouring fields',
  'lede': 'IB papers became more similar to SMJ papers through the 1990s, in their text and in their references, and have eased slightly '
          'away since the mid-2000s. Similarity to economics and finance has declined since the early 1980s, similarity to organizational '
          'behaviour has increased, and the share of references to IB journals themselves has risen.',
  'stats': [['{smj_cite_peak}', 'of IB references went to strategy journals in 2000 to 2004'],
            ['{smj_cite_now}', 'in 2020 to 2024'],
            ['{self_cite_now}', 'of IB references now go to IB journals'],
            ['{fin_cite_1980}', 'of IB references went to the Journal of Finance in the early 1980s']],
  'sections': [{'chart': 'drift',
                'q': 'How close is IB research to its neighbouring fields?',
                'title': "How alike IB papers and each field's flagship journal read",
                'caption': 'Cosine similarity between the average IB-journal paper and the average paper of each journal in the same five '
                           'years. Two random halves of one journal score about 0.998.',
                'steps': [{'hl': ['SMJ'],
                           'text': 'In the early 1980s, the average IB paper and the average SMJ paper scored {smj_sim_1980} on this '
                                   'similarity measure.'},
                          {'hl': ['SMJ'], 'text': 'By the late 1990s they had converged to {smj_sim_1995}.'},
                          {'hl': ['SMJ'],
                           'text': 'Since 2010 the two have drifted slightly apart again, to {smj_sim_2020} in 2020 to 2024. The pattern '
                                   'is the same with JIBS alone.'},
                          {'hl': ['AER', 'JF'],
                           'text': 'Similarity to the American Economic Review fell from {aer_sim_1980} in the early 1980s to '
                                   '{aer_sim_2020} in 2020 to 2024; similarity to the Journal of Finance followed a similar path.'},
                          {'hl': ['JM'],
                           'text': 'Similarity to the Journal of Marketing stayed close to its earlier level until the early 2000s, then '
                                   'fell.'},
                          {'hl': ['JAP'],
                           'text': 'Similarity to organizational behaviour, measured by the Journal of Applied Psychology, has increased, '
                                   'alongside research on expatriates, teams, culture and leadership.'}]},
               {'chart': 'cites',
                'q': 'Which fields do IB papers cite?',
                'title': "Where IB-journal papers' references go",
                'caption': 'Share of references to the 21 journals in our data. About 40% of all references point to these journals.',
                'steps': [{'hl': ['Strategy (SMJ, Strategy Science)'],
                           'text': 'In the early 1980s, almost no references in IB-journal papers went to SMJ. By 2000 to 2004, '
                                   '{smj_cite_peak} did.'},
                          {'hl': ['Strategy (SMJ, Strategy Science)'], 'text': 'Since then the share has fallen back to {smj_cite_now}.'},
                          {'hl': ['IB journals'],
                           'text': 'Over the same period the share of references to IB journals rose from {self_cite_1990} in the early '
                                   '1990s to {self_cite_now} in 2020 to 2024.'},
                          {'hl': ['Finance', 'Economics'],
                           'text': 'In the early 1980s, {fin_cite_1980} of IB references went to the Journal of Finance and '
                                   '{aer_cite_1980} to the AER. In 2020 to 2024 each received about one percent.'},
                          {'hl': ['Marketing'],
                           'text': 'References to the Journal of Marketing peaked at {jm_cite_peak} in the late 1980s and were '
                                   '{jm_cite_now} in 2020 to 2024.'},
                          {'hl': ['Other management'],
                           'text': 'Management journals such as AMJ, AMR, Organization Science and JMS received between a quarter and a '
                                   'third of IB references throughout.'}]},
               {'chart': 'smjcites',
                'q': 'How often does SMJ cite the IB journals?',
                'title': "Share of SMJ papers' references that go to IB journals",
                'caption': 'References to the 21 journals in our data.',
                'steps': [{'hl': ['SMJ citing IB journals'],
                           'text': 'In the other direction, the share of SMJ references going to IB journals peaked at {smj_to_ib_peak} in '
                                   '2000 to 2004 and was {smj_to_ib_now} in 2020 to 2024.'}]}]}]

CHAPTERS.append({'slug': 'world-events',
  'q': 'Which world events has IB studied?',
  'title': 'World events in IB research',
  'lede': 'We list {ev_n} events since 1970 that changed the conditions for international business and count the IB papers that study '
          'each one. {ev_ten} events are studied by ten papers or more; {ev_zero} are studied by none. The first paper usually appears '
          'about {ev_lag} years after the event.',
  'stats': [['{ev_n}', 'events'], ['{ev_ten}', 'studied by ten or more IB papers'], ['{ev_lag} years', 'median time to the first paper']],
  'sections': [{'chart': 'events_early',
                'q': 'Which events before 2000 did IB study?',
                'title': 'Events from 1970 to 1999 and the IB papers that study them',
                'caption': 'Diamond: the event. Circles: IB papers that study it, by year of publication; larger circles mean more papers. '
                           'A paper counts when its title or abstract names the event and a reading shows the event is its subject or '
                           'research setting, not only background. Hover over a row for the most cited papers.',
                'steps': [{'hl': [],
                           'text': 'Each row is one event. The diamond marks when it happened; the circles to its right are IB papers '
                                   'that study it.'},
                          {'hl': ['Trade and economic integration'],
                           'text': 'Among events before 2000, trade agreements drew steady work: the founding of the WTO ({ev_wto} '
                                   'papers), the GATT and its Uruguay Round ({ev_gatt}), NAFTA ({ev_nafta}) and the euro ({ev_euro}).'},
                          {'hl': ['Politics and conflict'],
                           'text': 'The end of communism in Europe was studied quickly: the first papers on the fall of the Berlin Wall '
                                   'appear within two years. Together with the dissolution of the Soviet Union, these events account '
                                   'for {ev_wall_soviet} papers.'},
                          {'hl': ['Economic and financial crises'],
                           'text': 'The Asian financial crisis is the most studied crisis of this period ({ev_asia} papers), often as '
                                   'a natural experiment. The oil crises, the Plaza Accord and the Russian crisis of 1998 are not '
                                   'studied by any IB paper in our data.'},
                          {'hl': ['Reforms, rules and state policy'],
                           'text': 'Rules can matter as much as shocks. The US Foreign Corrupt Practices Act of 1977 and the later OECD '
                                   'anti-bribery convention are studied by {ev_fcpa} papers, from 1980 to today.'}]},
               {'chart': 'events_late',
                'q': 'And which events since 2000?',
                'title': 'Events from 2000 onward and the IB papers that study them',
                'caption': 'As above. The most recent years are incomplete because papers take two to three years to be published.',
                'steps': [{'hl': [],
                           'text': 'Since 2000 the list is longer, and so are the rows of circles: more events, and more papers on each.'},
                          {'hl': ['Disasters and pandemics'],
                           'text': 'The COVID-19 pandemic is the most studied event in our list, with {ev_covid} papers, the first in '
                                   '2020. Earlier disasters drew few: the Rana Plaza collapse {ev_rana}, the Fukushima disaster none.'},
                          {'hl': ['Politics and conflict'],
                           'text': 'Political events now draw the most work: the rise of populism and deglobalization ({ev_pop} papers), '
                                   'terrorism after 2001 ({ev_terror}), the US-China trade war ({ev_trade}) and technology decoupling '
                                   '({ev_tech}), Russia\'s invasion of Ukraine ({ev_ukr}) and Brexit ({ev_brexit}).'},
                          {'hl': ['Economic and financial crises', 'Trade and economic integration'],
                           'text': 'The global financial crisis is studied by {ev_gfc} papers, many years after it. The European '
                                   'sovereign debt crisis is not studied by any.'},
                          {'hl': ['Reforms, rules and state policy', 'Technology'],
                           'text': 'Among policies, the Belt and Road Initiative draws {ev_bri} papers and mandatory IFRS adoption '
                                   '{ev_ifrs}; the Paris climate agreement {ev_paris}. Generative AI appears in {ev_ai} papers so far.'}]}]})
