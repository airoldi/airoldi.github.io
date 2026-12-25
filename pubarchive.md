---
layout: page
title: Archive of Scholarly Work 
permalink: /pubarchive/
---
{% comment %} The list is in _data/publications.yml, the totals and the date are in _data/scholar.yml. {% endcomment %}
{% assign s = site.data.scholar %}
A list of my scholarly work can be found on [Google Scholar](http://scholar.google.com/citations?user=XKCyZk0AAAAJ&sortby=pubdate). This is a local copy linked to PDFs. 
<small><i>&nbsp;&nbsp;(last updated on {{ s.updated }})</i></small>

      Summary statistics                                                                                  
                                      All        Since {{ s.since }}                                               
               Citations:          {{ s.citations[0] }}            {{ s.citations[1] }}                                               
                 h-index:              {{ s.h_index[0] }}                {{ s.h_index[1] }}                                               
               i10-index:             {{ s.i10_index[0] }}                {{ s.i10_index[1] }}                                               

<br>
<h3><b><u>Google Scholar archive</u></b> &nbsp;&nbsp;&nbsp; <small>(</small><a href="#misc"><small>Other reports</small></a><small>)</small></h3>
<ol reversed>
{%- assign years = site.data.publications | group_by: "year" | sort: "name" | reverse -%}
{%- for y in years %}
<h3><b><u>{{ y.name }}</u></b></h3>
{%- assign works = y.items | sort: "cites" | reverse -%}
{%- for p in works %}
{%- assign title = p.title | xml_escape -%}
{%- assign authors = p.authors | xml_escape | replace: "EM Airoldi", "<i><u>EM Airoldi</u></i>" | replace: "E Airoldi", "<i><u>E Airoldi</u></i>" -%}
{%- assign pdf = "" -%}
{%- if p.pdf %}{% assign slash = p.pdf | slice: 0 %}{% if slash == "/" %}{% assign pdf = p.pdf %}{% else %}{% assign pdf = "/files/pubs/" | append: p.pdf %}{% endif %}{% endif -%}
{%- assign to = "" -%}
{%- if p.link %}{% assign to = p.link %}{% elsif p.scholar != "" %}{% capture to %}https://scholar.google.com/scholar?oi=bibs&cluster={{ p.scholar }}&btnI=1&hl=en{% endcapture %}{% elsif pdf != "" %}{% assign to = pdf %}{% endif %}
<li><table style="width: 100%;"><tr><td style="vertical-align: baseline; width: 100%;"><p>{% if to != "" %}<a href="{{ to }}" target="_blank">{{ title }}</a>{% else %}{{ title }}{% endif %} &nbsp;{% if pdf != "" %} (<a href="{{ pdf }}">pdf</a>){% endif %}{% if p.appendix %} (<a href="{{ p.appendix }}">web&nbsp;appendix</a>){% endif %}{% if p.code %} (<a href="{{ p.code }}">code</a>){% endif %}<br>{% if p.venue != "" %}<b><i>{{ p.venue | xml_escape }}</i></b>, {% endif %}{{ p.details | xml_escape }}<br>By {{ authors }}</p></td><td style="vertical-align: baseline; white-space: nowrap; text-align: right;"><p>({{ p.cites }} cit.)</p></td></tr></table></li>
{%- endfor -%}
{%- endfor %}
</ol>


<br>
<h3><b><u><a name=misc></a>Other reports</u></b>  &nbsp;&nbsp;&nbsp; <small>(</small><a href="#"><small>Google Scholar archive</small></a><small>)</small></h3>
<!--ul style="list-style-type:none;"-->
<ul>
<li><p>A linear model framework for genome-scale functional analysis based on the gene ontology<br><b><i>Princeton University, Lewis-Sigler Institute</i></b>, 2009<br>By T Hashimoto✝, DJ Gresham, D Botstein, <i><u>EM Airoldi</u></i></p></li>
<li><p>Weak convergence of probability measures, with an application to Girone-Cifarelli (in Italian)<br><b><i>Bocconi University, Institute for Quantitative Methods</i></b>, 1998<br><i><u>EM Airoldi</u></i></p></li>
</ul>

