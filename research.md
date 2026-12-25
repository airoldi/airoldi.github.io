---
layout: page
title: Research
permalink: /research/
---
{% comment %} The lists come from the CV, through _data/research.yml. {% endcomment %}
Over 175 publications can be found on [Google Scholar](http://scholar.google.com/citations?user=XKCyZk0AAAAJ&sortby=pubdate), or on this local [archive](https://airoldi.github.io/pubarchive/). The symbol ✝ denotes current/former student/postdoc supervised by me, solely or jointly, when the research was carried out.

{% for s in site.data.research %}
<p><strong>{{ s.heading }}</strong></p>
{% if s.heading == "Pre-prints" %}<ul style="list-style: none;">{% else %}<ol reversed>{% endif %}
{%- for p in s.items %}
{%- assign w = nil -%}
{%- if p.work %}{% assign w = site.data.publications | where: "title", p.work | first %}{% endif -%}
{%- assign pdf = "" -%}
{%- if w.pdf %}{% assign slash = w.pdf | slice: 0 %}{% if slash == "/" %}{% assign pdf = w.pdf %}{% else %}{% assign pdf = "/files/pubs/" | append: w.pdf %}{% endif %}{% endif -%}
<li><p>{{ p.text }}{% if pdf != "" %} (<a href="{{ pdf }}">pdf</a>){% endif %}{% if w.appendix %} (<a href="{{ w.appendix }}">web&nbsp;appendix</a>){% endif %}{% if w.code %} (<a href="{{ w.code }}">code</a>){% endif %}</p></li>
{%- endfor %}
{% if s.heading == "Pre-prints" %}</ul>{% else %}</ol>{% endif %}
{% endfor %}
