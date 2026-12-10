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
                'caption': 'Each cell is the share of a journal\'s papers in five years that count as IB papers (closest neighbours '
                           'mostly IB papers, and IB terms used). Blank cells: fewer than 30 papers. Hover over a cell.',
                'steps': [{'hl': [],
                           'text': 'IB research is not confined to the seven IB journals. Each row shows what share of a neighbouring '
                                   'journal\'s papers count as IB papers; darker cells mean more IB work.'},
                          {'hl': ['Strategic Management Journal'],
                           'text': 'In the Strategic Management Journal the share peaked at {smj_ib_peak} in {smj_ib_peak_w} and was '
                                   '{smj_ib_now} in 2020 to 2024.'},
                          {'hl': ['Journal of Management Studies', 'Academy of Management Journal'],
                           'text': 'The Journal of Management Studies published the most IB work among general management journals in '
                                   'recent years: up to {jms_ib_peak} of its papers, {jms_ib_now} in 2020 to 2024. In AMJ the share '
                                   'peaked at {amj_ib_peak} and was {amj_ib_now} in 2020 to 2024.'},
                          {'hl': ['American Economic Review', 'Journal of Marketing'],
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
                           'text': 'Among more recent papers, {canon_2000} is cited by {canon_2000_n} IB papers and {canon_2010} by '
                                   '{canon_2010_n}. Recent papers have had less time to collect citations.'}]}]},
 {'slug': 'theories',
  'q': 'Which theories does IB use?',
  'title': 'Theories in IB papers',
  'lede': 'The share of IB papers whose title or abstract draws on one of {n_theories} established theories has risen from almost none '
          'before 1990 to about a third. Institutional theory has been the most used since the mid-2000s; internalization and '
          'transaction cost theory has remained steady.',
  'stats': [['{inst_now}', 'of IB papers in 2020 to 2024 use institutional theory'],
            ['{any_theory_now}', 'use at least one of {n_theories} theories']],
  'sections': [{'chart': 'theory_any',
                'q': 'How often do IB papers use a theory?',
                'title': 'Share of IB papers that use at least one theory',
                'caption': 'A paper counts as using a theory when its title or abstract refers to it ({n_theories} theories; the '
                           'dictionary is on the Method page). Three-year rolling average. Choose journals above the chart.',
                'steps': [{'hl': ['Uses a theory'],
                           'text': 'Before 1990, almost no IB abstract referred to a theory. Part of this is a change in how abstracts '
                                   'are written: early abstracts are short and descriptive.'},
                          {'hl': ['Uses a theory'],
                           'text': 'The share rose steadily to {any_theory_now} in 2020 to 2024. Two thirds of IB papers still describe '
                                   'their contribution without referring to any of these theories.'}]},
               {'html': 'theory_cards',
                'q': 'Which theories rose and fell?'},
               {'chart': 'theory_heat',
                'q': 'Which areas use which theories?',
                'title': 'Share of each area\'s IB papers that use each theory, 2005 to 2024',
                'caption': 'Each cell is the share of the area\'s papers from 2005 to 2024 whose title or abstract refers to the '
                           'theory. Click an area name to open it.',
                'steps': [{'hl': [],
                           'text': 'Different parts of IB lean on different theories. Darker cells show where a theory is used most.'},
                          {'hl': ['Institutional theory'],
                           'text': 'Institutional theory is used across most areas, most of all in sustainability and CSR, and in '
                                   'institutions, politics and governance.'},
                          {'hl': ['Cultural dimensions (Hofstede, GLOBE)', 'Uppsala model and psychic distance', 'Liability of foreignness'],
                           'text': 'Some theories belong mostly to one area: cultural dimensions to culture and people, the Uppsala '
                                   'model to internationalization and MNE strategy. Liability of foreignness appears in a few percent '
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
          'followed by Asia and North America. Most papers are now written by teams, and a growing share by teams spread across '
          'countries.',
  'stats': [['{na_1975}', 'of IB authorship in North America, late 1970s'],
            ['{na_2020}', 'in 2020 to 2024'],
            ['{multictry_now}', 'of papers in 2020 to 2024 have co-authors in several countries']],
  'sections': [{'chart': 'geo',
                'q': 'Which continents do IB authors work in?',
                'title': 'Share of IB authorship by continent',
                'caption': 'Each author counts by the institution printed on the paper at the time of publication; authors of one '
                           'paper share it equally. Five-year windows. Choose journals above the chart.',
                'steps': [{'hl': ['North America'],
                           'text': 'North American institutions accounted for {na_1975} of IB authorship in the late 1970s and {na_2020} '
                                   'in 2020 to 2024.'},
                          {'hl': ['Europe'], 'text': 'Europe is now the largest home of IB research, with {eu_2020} of authorship.'},
                          {'hl': ['Asia'], 'text': 'Asia grew from {as_1975} to {as_2020}.'},
                          {'hl': ['Oceania', 'Latin America', 'Africa'],
                           'text': 'Australia and New Zealand account for {oc_2020}; Latin America for {la_2020} and Africa for {af_2020}.'}]},
               {'chart': 'countries',
                'q': 'Which countries and regions?',
                'title': 'Share of IB authorship, 1995 to 2004 and 2015 to 2024',
                'caption': 'The 16 countries and regions with the largest share in 2015 to 2024. Hong Kong, Macau and Taiwan are shown '
                           'separately from mainland China, as regions. Fractional counting by the institution printed on each paper.',
                'steps': [{'hl': ['all'],
                           'text': 'The United States had {us_early} of IB authorship in 1995 to 2004 and {us_late} in 2015 to 2024.'},
                          {'hl': ['rise'],
                           'text': 'Mainland China grew from {cn_early} to {cn_late}; the United Kingdom accounts for {gb_late}.'}]},
               {'chart': 'insts',
                'q': 'Which institutions?',
                'title': 'Institutions with the largest share of IB authorship',
                'caption': 'Fractional counting by the institution printed on each paper at the time of publication, so a scholar who '
                           'moved counts for the institution they were at when each paper appeared.',
                'steps': [{'hl': ['1995 to 2004'], 'text': 'The three institutions with the largest share of IB authorship in 1995 to 2004: {inst_early_3}.'},
                          {'hl': ['2005 to 2014'], 'text': 'In 2005 to 2014: {inst_mid_3}.'},
                          {'hl': ['2015 to 2024'], 'text': 'In 2015 to 2024: {inst_late_3}.'}]},
               {'chart': 'collab',
                'q': 'How do IB authors work together?',
                'title': 'IB papers by type of author team',
                'caption': 'Share of papers each year with at least one affiliation recorded. Choose journals above the chart.',
                'steps': [{'hl': ['Single author'],
                           'text': 'In the 1980s, {single_1980} of IB papers had a single author. In 2020 to 2024, {single_now} did.'},
                          {'hl': ['Several countries'],
                           'text': 'Teams spread across countries went from {multictry_1980} of papers in the 1980s to {multictry_now} in '
                                   '2020 to 2024, the most common type of team today.'}]}]},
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
