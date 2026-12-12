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
                           'mostly IB papers, and IB terms used). Blank cells: fewer than 30 papers. Switch to Number to see how many IB papers each '
                           'journal published. Hover over a cell.',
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
                           'so the ranking reflects use within IB research. The lighter bars show how often all other works in OpenAlex cite '
                           'the same paper. Colours show the paper\'s area on the map. The line '
                           'on the right shows how many IB papers cited it each year, each line on its own scale. Click a row to '
                           'open the paper.',
                'steps': [{'hl': [],
                           'text': 'Counting only citations from other IB papers shows which work the field itself builds on.'},
                          {'hl': ['1970s'],
                           'text': 'The most cited IB paper is {canon_top}, cited by {canon_top_n} IB papers.'},
                          {'hl': ['1980s', '1990s'],
                           'text': 'From the 1980s, {canon_1980} leads with {canon_1980_n} citations; from the 1990s, {canon_1990} '
                                   'with {canon_1990_n}.'},
                          {'hl': ['2000s', '2010s'],
                           'text': 'Among more recent papers, {canon_2000} is cited by {canon_2000_n} IB papers and {canon_2010} by '
                                   '{canon_2010_n}. Recent papers have had less time to collect citations.'},
                          {'hl': [],
                           'text': 'The lines on the right show when each paper was used. For most of these papers, IB citations peaked '
                                   'in the 2010s or later, long after publication, partly because the field itself has grown.'}]}]},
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
               {'chart': 'theory_trend',
                'q': 'How do the theories compare?',
                'title': 'Share of IB papers that use each theory',
                'caption': 'Three-year rolling average. Click a theory below the chart to show or hide its line; hover over a line to '
                           'read it. Switch between share and number of papers, and choose journals, above the chart.',
                'steps': [{'hl': ['Institutional theory', 'Internalization and transaction costs'],
                           'text': 'In the 1990s, internalization and transaction cost theory was the most used. Institutional theory '
                                   'overtook it in the mid-2000s and has led since.'},
                          {'hl': ['Stakeholder theory and legitimacy', 'Dynamic capabilities'],
                           'text': 'Stakeholder theory and legitimacy is now the second most used theory. Dynamic capabilities is used '
                                   'by more than twice as many papers, as a share, as in the 2000s.'},
                          {'hl': ['Knowledge-based view and learning', 'Network theory and social capital', 'Agency theory'],
                           'text': 'The knowledge-based view, network theory and agency theory peaked in the 2010s and are used less '
                                   'often now.'},
                          {'hl': ['Eclectic paradigm (OLI)', 'Uppsala model and psychic distance'],
                           'text': 'Two theories that originated in IB, the eclectic paradigm and the Uppsala model, are each used by '
                                   'fewer than one paper in fifty.'}]},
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
                'caption': 'Areas on the left cite areas on the right; the width of each band is the number of citations, and the '
                           'height of each bar the area\'s total. A band to the same area on the right is citation within the area. Only '
                           'citations between IB papers on the map are counted. Hover over an area or a band.',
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
                           'papers. Choose any two periods above the chart, or open a large view of all 50 topics; the text describes the default '
                           'comparison. Colours show the area. Click a bar to open the topic.',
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
                           'paper share it equally. Three-year rolling average. Choose journals, or switch to number of papers, above the chart.',
                'steps': [{'hl': ['North America'],
                           'text': 'North American institutions accounted for {na_1975} of IB authorship in the late 1970s and {na_2020} '
                                   'in 2020 to 2024.'},
                          {'hl': ['Europe'], 'text': 'Europe is now the largest home of IB research, with {eu_2020} of authorship.'},
                          {'hl': ['Asia'], 'text': 'Asia grew from {as_1975} to {as_2020}.'},
                          {'hl': ['Oceania', 'Latin America', 'Africa'],
                           'text': 'Australia and New Zealand account for {oc_2020}; Latin America for {la_2020} and Africa for {af_2020}.'}]},
               {'chart': 'worldmap',
                'q': 'Where in the world is IB written?',
                'title': 'Share of IB authorship by country or region',
                'caption': 'Each circle is a country or region, sized by its share of IB authorship (fractional counting by the '
                           'institution printed on each paper; five-year rolling average) and coloured by continent. Move the slider '
                           'or press Play to see the years. Hong Kong SAR, Macao SAR and Taiwan region are shown separately from '
                           'mainland China, as regions of China. Hover over a circle.',
                'steps': [{'hl': [],
                           'text': 'Press Play to watch IB research spread from North America and Western Europe to the rest of the world.'},
                          {'hl': ['United States', 'Canada'],
                           'text': 'Until the early 2000s, more than half of IB authorship came from North America.'},
                          {'hl': ['United Kingdom', 'Germany', 'Spain', 'Italy', 'Denmark', 'Netherlands', 'France', 'Sweden', 'Finland', 'Norway', 'Austria'],
                           'text': 'Europe now has the largest share of any continent.'},
                          {'hl': ['Mainland China', 'Hong Kong SAR', 'Taiwan region', 'South Korea', 'India', 'Japan', 'Singapore'],
                           'text': 'Asia has grown fastest, led by mainland China.'}]},
               {'chart': 'countries',
                'q': 'Which countries and regions?',
                'title': 'Share of IB authorship by country or region, year by year',
                'caption': 'Countries and regions that were among the ten largest in any year since 1995, ordered by their share in '
                           'the latest year. Each panel has its own scale; the numbers mark the first and latest year. Hong Kong SAR, '
                           'Macao SAR and Taiwan region are shown separately from mainland China, as regions of China. Fractional counting by the '
                           'institution printed on each paper; five-year rolling average. Switch to number of papers above the chart; '
                           'hover over a panel for each year.',
                'steps': [{'hl': [],
                           'text': 'Authors from {n_ctry} countries and regions have written IB papers. These panels show the ones '
                                   'that were among the ten largest in any year since 1995.'},
                          {'hl': ['United States'],
                           'text': 'The United States has had the largest share every year. It fell from {us_early} of IB authorship in '
                                   '1995 to 2004 to {us_late} in 2015 to 2024.'},
                          {'hl': ['Mainland China'],
                           'text': 'Mainland China rose from {cn_early} in 1995 to 2004 to {cn_late} in 2015 to 2024, and now has the '
                                   '{cn_rank_now} largest share.'},
                          {'hl': ['United Kingdom', 'Germany', 'Spain', 'Italy', 'Denmark', 'Netherlands', 'France', 'Sweden', 'Finland', 'Norway'],
                           'text': 'Most of the other large shares are European; the United Kingdom accounts for {gb_late}.'},
                          {'hl': ['Hong Kong SAR', 'Sweden'],
                           'text': 'Some early centres of IB research now have smaller shares. Hong Kong SAR had the third largest share from '
                                   'the late 1990s to the mid-2000s and Sweden the fifth; both are now outside the ten largest.'}]},
               {'html': 'inst_table',
                'q': 'Which institutions?'},
               {'chart': 'collab',
                'q': 'How do IB authors work together?',
                'title': 'IB papers by type of author team',
                'caption': 'Share of papers each year with at least one affiliation recorded. Choose journals above the chart.',
                'steps': [{'hl': ['Single author'],
                           'text': 'In the 1980s, {single_1980} of IB papers had a single author. In 2020 to 2024, {single_now} did.'},
                          {'hl': ['Several countries'],
                           'text': 'Teams spread across countries went from {multictry_1980} of papers in the 1980s to {multictry_now} in '
                                   '2020 to 2024, the most common type of team today.'}]},
               {'html': 'coauthor_arcs',
                'q': 'Which countries write IB papers together?'}]},
 {'slug': 'neighbouring-fields',
  'q': 'How close is IB to its neighbouring fields?',
  'title': 'IB and its neighbouring fields',
  'lede': 'IB papers grew closer in content to strategy papers through the 1990s and have moved away again since the mid-2000s. '
          'Economics and finance papers have become steadily less like IB papers since the early 1980s, and marketing papers since '
          'the 1990s. In their references, IB papers now cite the IB journals themselves more than any other field.',
  'stats': [['{ov_smj_2000} of 10', 'nearest papers from SMJ, 2000 to 2004'],
            ['{ov_smj_2020} of 10', 'in 2020 to 2024'],
            ['{self_cite_now}', 'of IB references now go to IB journals']],
  'sections': [{'chart': 'drift',
                'q': 'How close is IB research to its neighbouring fields?',
                'title': 'How much IB papers overlap in content with each field\'s flagship journal',
                'caption': 'For each field and five-year window, we pool equal numbers of IB-journal papers and the field journal\'s '
                           'papers, and for each IB paper find the ten papers whose titles and abstracts are most like it (compared '
                           'with a language model; see the Method page). The distance from the centre shows how many of those ten '
                           'come from the field journal. Each arc runs clockwise from 1980 to 2024; dots grow with time. Hover over a dot.',
                'steps': [{'hl': [],
                           'text': 'If IB papers and, say, SMJ papers could not be told apart, five of the ten papers most like an IB '
                                   'paper would be SMJ papers. If they had nothing in common, none would. The nearer a field sits to '
                                   'the centre, the more its papers overlap with IB.'},
                          {'hl': ['SMJ'],
                           'text': 'In the early 1980s, {ov_smj_1980} of the ten nearest papers came from SMJ. By 2000 to 2004 it was '
                                   '{ov_smj_2000}, the closest any field has come.'},
                          {'hl': ['SMJ'],
                           'text': 'Since then strategy and IB have moved apart again, to {ov_smj_2020} in 2020 to 2024.'},
                          {'hl': ['AER', 'JF'],
                           'text': 'Economics and finance were near neighbours in the early 1980s ({ov_aer_1980} and {ov_jf_1980} of '
                                   'ten) and are now far away ({ov_aer_2020} and {ov_jf_2020}).'},
                          {'hl': ['JM'],
                           'text': 'Marketing came closest in the early 1990s ({ov_jm_1990}) and has moved away since, to {ov_jm_2020}.'},
                          {'hl': ['JAP', 'AMJ'],
                           'text': 'Organizational behaviour has stayed at a distance throughout, at {ov_jap_2020} of ten in 2020 to '
                                   '2024. The Academy of Management Journal, which covers all of management, sits at {ov_amj_2020}.'}]},
               {'chart': 'cites',
                'q': 'Which fields do IB papers cite?',
                'title': "Where IB-journal papers' references go",
                'caption': 'Share of references to the 21 journals in our data. About 40% of all references point to these journals.',
                'steps': [{'hl': ['Strategy'],
                           'text': 'In the early 1980s, almost no references in IB-journal papers went to SMJ. By 2000 to 2004, '
                                   '{smj_cite_peak} did.'},
                          {'hl': ['Strategy'], 'text': 'Since then the share has fallen back to {smj_cite_now}.'},
                          {'hl': ['IB journals'],
                           'text': 'Over the same period the share of references to IB journals rose from {self_cite_1990} in the early '
                                   '1990s to {self_cite_now} in 2020 to 2024.'},
                          {'hl': ['Finance', 'Economics'],
                           'text': 'In the early 1980s, {fin_cite_1980} of IB references went to the Journal of Finance and '
                                   '{aer_cite_1980} to the AER. In 2020 to 2024 each received about one percent.'},
                          {'hl': ['Marketing'],
                           'text': 'References to the Journal of Marketing peaked at {jm_cite_peak} in the late 1980s and were '
                                   '{jm_cite_now} in 2020 to 2024.'},
                          {'hl': ['Management'],
                           'text': 'Management journals such as AMJ, AMR, Organization Science and JMS received between a quarter and a '
                                   'third of IB references throughout.'}]},
               {'chart': 'intoib',
                'q': 'How often do the other journals cite IB journals?',
                'title': 'Share of references that go to the IB journals, by citing journal',
                'caption': 'References to the 21 journals in our data. Darker cells mean a larger share. Hover over a cell for the number of references.',
                'steps': [{'text': 'In the other direction, the Journal of Management Studies sends the largest share of its references to the '
                                   'IB journals: {into_jms_now} in 2020 to 2024.'},
                          {'text': 'For the Strategic Management Journal the share peaked at {into_smj_peak} and was {into_smj_now} in 2020 to 2024.'},
                          {'text': 'Economics and finance journals rarely cite the IB journals: {into_aer_now} of AER references and '
                                   '{into_jf_now} of Journal of Finance references in 2020 to 2024.'}]}]}]

CHAPTERS.insert(5, {'slug': 'methods-and-data',
  'q': 'How is IB research done, and with which data?',
  'title': 'Methods and data in IB papers',
  'lede': 'We read the title and abstract of {m_n} IB papers published from 1990 to 2024 and recorded the design, the data, the countries '
          'and the theories each one names. Whatever an abstract does not say is left blank, so every share here describes what '
          'abstracts report, not everything a paper does.',
  'stats': [['{m_quant_now}', 'of IB papers in 2024 are quantitative'], ['{m_multi_now}', 'of empirical papers in 2024 use data from two or more countries'],
            ['{m_n}', 'papers read (title and abstract only)']],
  'sections': [{'chart': 'meth_design',
                'q': 'What kinds of studies does IB publish?',
                'title': 'Research design of IB papers',
                'caption': 'Share of IB papers by research design, three-year rolling average. Designs are assigned from the abstract by a language model ({m_n} papers with an abstract; {m_noabs} papers without one are left out). In a check of 100 papers read by two models, the designs agreed in 97 cases.',
                'steps': [{'text': 'Quantitative studies make up most of IB research and were {m_quant_now} of papers in 2024.'},
                          {'text': 'Qualitative studies grew from {m_qual_90} of papers in the early 1990s to {m_qual_now} in 2024, while conceptual papers fell from {m_conc_90} to {m_conc_now}.'}]},
               {'chart': 'meth_data',
                'q': 'What data do empirical IB papers use?',
                'title': 'Data used in empirical papers',
                'caption': 'Share of empirical papers (quantitative, qualitative, mixed and experimental) that name each kind of data in the abstract. A paper can name more than one. Three-year rolling average.',
                'steps': [{'hl': ['Archival data', 'Survey', 'Case study'], 'text': 'Archival data, such as company filings and databases, is the most common source, followed by surveys and case studies.'}]},
               {'chart': 'meth_where',
                'q': 'Where do the data come from, and where are the authors?',
                'title': 'Countries whose data empirical IB papers use, and countries where the authors work',
                'caption': 'Share of empirical papers that name the country in the abstract (where the data come from), and share of the same papers with an author at an institution in that country (where the authors are). Switch views above the chart. A paper counts once for each country. Only papers whose abstract names a country are included.',
                'steps': [{'text': 'The United States and China are the two most studied countries. Compare the two views to see which countries are studied more, or less, than their scholars would suggest.'}]},
               {'chart': 'meth_multi',
                'q': 'How many countries does a study cover?',
                'title': 'Single-country and multi-country studies',
                'caption': 'Share of empirical papers whose abstract names at least one country ({m_nc} papers). One country means one named country or a stated count of one; two or more means two or more named countries or a stated count. Three-year rolling average.',
                'steps': [{'hl': ['Two or more countries', 'One country'], 'text': 'Studies with data from two or more countries were {m_multi_90} of these papers in the early 1990s and {m_multi_now} in 2024.'},
                          {'hl': ['China only'], 'text': 'Studies that use data from China alone grew from {m_china_90} to {m_china_now} of these papers.'}]},
               {'chart': 'meth_theory',
                'q': 'Which theories do the papers name?',
                'title': 'Theories named in IB abstracts',
                'caption': 'Share of IB papers whose abstract names each theory; up to three theories were recorded per paper. This reads the abstract with a language model and is separate from the keyword count in chapter 2. Three-year rolling average.',
                'steps': [{'hl': ['Institutional theory', 'Resource-based view', 'Transaction cost economics', 'Cultural dimensions'], 'text': 'Institutional theory is named most often. {m_theory_now} of papers in 2024 name at least one theory, up from {m_theory_90} in the early 1990s.'}]},
               {'chart': 'meth_ident',
                'q': 'How do quantitative papers establish causes?',
                'title': 'Empirical strategies named in quantitative abstracts',
                'caption': 'Share of quantitative and mixed-methods papers whose abstract names each strategy. Abstracts often leave the strategy out, so these shares are lower bounds. Three-year rolling average.',
                'steps': [{'hl': ['Fixed effects', 'Difference in differences', 'Instrumental variables', 'Event study'], 'text': 'Methods designed to show cause and effect, such as difference in differences and instrumental variables, are named more often than in the 1990s, but remain a small share of abstracts.'}]}]})

CHAPTERS.append({'slug': 'world-events',
  'q': 'Which world events has IB studied?',
  'title': 'World events in IB research',
  'lede': 'We list {ev_n} events since 1970 that changed the conditions for international business and count the IB papers that study '
          'each one. {ev_ten} events are studied by ten papers or more; {ev_zero} are studied by none. The first paper usually appears '
          'about {ev_lag} years after the event.',
  'stats': [['{ev_n}', 'events'], ['{ev_ten}', 'studied by ten or more IB papers'], ['{ev_lag} years', 'median time to the first paper']],
  'custom': 'events',
  'sections': []})
