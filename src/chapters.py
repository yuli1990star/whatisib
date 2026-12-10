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
                'caption': 'Three-year rolling average. Title and abstract searched for {n_theories} theories; the dictionary is on the '
                           'Method page.',
                'steps': [{'hl': ['Names a theory'],
                           'text': 'Before 1990, almost no IB abstract named a theory. Part of this is a change in how abstracts are '
                                   'written: early abstracts are short and descriptive.'},
                          {'hl': ['Names a theory'],
                           'text': 'The share rose steadily to {any_theory_now} in 2020 to 2024. Two thirds of IB papers still describe '
                                   'their contribution without naming any of these theories.'}]},
               {'chart': 'theories',
                'q': 'Which theories rose and fell?',
                'title': 'Share of IB papers that name each theory',
                'caption': 'Three-year rolling average; each band is the share of all IB papers that year that name the theory. A paper '
                           'can name several theories, so the bands add up to more than the share naming any. Hover over a band.',
                'steps': [{'hl': ['Internalization and transaction costs', 'Eclectic paradigm (OLI)', 'Uppsala model and psychic distance'],
                           'text': 'The theories of the multinational firm came first. Internalization and transaction cost theory is '
                                   "named in about {intl_now} of papers in 2020 to 2024, a share that has changed little since the "
                                   "1990s; Dunning's eclectic paradigm and the Uppsala model are each named in a small share."},
                          {'hl': ['Institutional theory'],
                           'text': 'Institutional theory went from almost nothing in the 1990s to {inst_now} of papers in 2020 to 2024, '
                                   'more than any other theory since the mid-2000s.'},
                          {'hl': ['Stakeholder theory and legitimacy', 'Dynamic capabilities'],
                           'text': 'Legitimacy and stakeholder arguments ({legit_now}) and dynamic capabilities ({dyncap_now}) are the '
                                   'other risers, in line with the growth of CSR and nonmarket topics.'},
                          {'hl': ['Resource-based view', 'Knowledge-based view and learning', 'Network theory and social capital'],
                           'text': 'The resource-based view, knowledge-based arguments and network theory arrived in the 1990s and have '
                                   'stayed at a few percent each since.'}]},
               {'chart': 'theory_heat',
                'q': 'Which areas use which theories?',
                'title': 'Share of each area\'s IB papers that name each theory, 2005 to 2024',
                'caption': 'Each cell is the share of the area\'s papers from 2005 to 2024 whose title or abstract names the theory. '
                           'Click an area name to open it.',
                'steps': [{'hl': [],
                           'text': 'Different parts of IB lean on different theories. Darker cells show where a theory is named most.'},
                          {'hl': ['Institutional theory'],
                           'text': 'Institutional theory is named across most areas, most of all in institutions, politics and '
                                   'governance, and in sustainability and CSR.'},
                          {'hl': ['Cultural dimensions (Hofstede, GLOBE)', 'Uppsala model and psychic distance', 'Liability of foreignness'],
                           'text': 'Some theories belong mostly to one area: cultural dimensions to culture and people, the Uppsala '
                                   'model to internationalization and MNE strategy. Liability of foreignness is named in a few percent '
                                   'of papers across most areas.'},
                          {'hl': ['Knowledge-based view and learning', 'Stakeholder theory and legitimacy'],
                           'text': 'Knowledge-based arguments are concentrated in knowledge and innovation across borders, and '
                                   'stakeholder and legitimacy arguments in sustainability and CSR.'}]}]},
 {'slug': 'rising-and-fading',
  'q': 'Which topics are rising, and which are fading?',
  'title': 'How topics have changed',
  'lede': 'Comparing 1995 to 2004 with 2015 to 2024, the share of IB papers on international joint ventures, cross-cultural management and '
          'global strategy has fallen, and the share on nonmarket strategy, CSR, entrepreneurship and capabilities has risen.',
  'stats': [['{ijv_early}', 'of IB papers on international joint ventures, 1995 to 2004'],
            ['{ijv_late}', 'in 2015 to 2024'],
            ['{nm_ratio}', 'growth in nonmarket and political strategy']],
  'sections': [{'chart': 'topicstack',
                'q': 'What does the field look like topic by topic?',
                'title': 'Share of IB papers in each of the 50 topics, 1980 to 2025',
                'caption': 'Shades of one colour belong to the same area. Hover to see a topic; click to open it.',
                'steps': [{'hl': [],
                           'text': 'Each band is one of the 50 topics on the map, as a share of all IB papers that year. Topics of the '
                                   'same area share a colour.'},
                          {'hl': ['International joint ventures', 'Cross-cultural management and leadership'],
                           'text': 'Some topics were large in the 1990s and have become smaller since, such as international joint '
                                   'ventures and cross-cultural management.'},
                          {'hl': ['Nonmarket and political strategy', 'Born globals and early internationalization', 'CSR and legitimacy in host countries'],
                           'text': 'Others have grown, such as nonmarket and political strategy, born globals, and CSR in host '
                                   'countries.'}]},
               {'chart': 'chord',
                'q': 'How do the areas of IB cite each other?',
                'title': 'Citations between the ten areas of IB research',
                'caption': 'Each ribbon is the number of times papers in one area cite papers in another; a ribbon that returns to '
                           'its own arc is citation within the area. Only citations between IB papers on the map are counted. '
                           'Hover over an area or a ribbon.',
                'steps': [{'hl': [],
                           'text': 'IB research is not a set of separate islands: {ch_cross} of all citations between IB papers go '
                                   'from one area to another.'},
                          {'hl': ['{ch_top}'],
                           'text': '{ch_top} is the area the field draws on most: it receives {ch_top_share} of all citations, from '
                                   'every other area.'},
                          {'hl': ['{ch_self_hi}'],
                           'text': '{ch_self_hi} is the most self-contained area: {ch_self_hi_v} of its citations stay within it.'},
                          {'hl': ['{ch_self_lo}'],
                           'text': '{ch_self_lo} looks outward most: only {ch_self_lo_v} of its citations stay within the area. '
                                   'Across the ten areas, the share that stays inside ranges from {ch_self_min} to {ch_self_max}.'}]},
               {'chart': 'diverge',
                'q': 'Which topics grew, and which shrank?',
                'title': 'Change in share of IB papers, 1995 to 2004 compared with 2015 to 2024',
                'caption': 'The ten largest declines and the ten largest gains among the 50 topics, in percentage points of all IB '
                           'papers. Colours show the area. Click a bar to open the topic.',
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
  'custom': 'events',
  'sections': []})
