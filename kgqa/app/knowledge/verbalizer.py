from rdflib import BNode, Literal, URIRef
from rdflib.namespace import RDF, RDFS, OWL

from app.settings import PREFIX_TEXT, LIST_LIMIT
from app.knowledge.graph import short, label_of, sparql_to_df
from app.knowledge.schema import UNION_QUERY

RESTRICTION_QUERY = PREFIX_TEXT + """
SELECT ?class ?via ?property ?kind ?value
WHERE {
    { ?class rdfs:subClassOf ?restriction . BIND("subClassOf" AS ?via) }
    UNION
    { ?class owl:equivalentClass/owl:intersectionOf/rdf:rest*/rdf:first ?restriction . BIND("equivalentClass" AS ?via) }
    ?restriction rdf:type owl:Restriction ;
                 owl:onProperty ?property ;
                 ?kind ?value .
    FILTER(?kind IN (owl:someValuesFrom, owl:allValuesFrom, owl:hasValue,
                     owl:cardinality, owl:minCardinality, owl:maxCardinality))
}
"""

KABKOTA_QUERY = """
SELECT ?kabKota ?label ?provinsi ?timbulan ?persen ?metode (COUNT(DISTINCT ?tps) AS ?jumlahTps)
WHERE {
    ?kabKota rdf:type sch:PemerintahKabupatenKota ;
             rdfs:label ?label ;
             sch:provinsi ?provinsi .
    OPTIONAL { ?kabKota sch:timbulanSampah ?timbulan }
    OPTIONAL { ?kabKota sch:persentaseSampahTerkelola ?persen }
    OPTIONAL {
        ?kabKota sch:menyediakan ?tpa .
        ?tpa sch:menggunakanMetode ?metodeIri .
        ?metodeIri rdfs:label ?metode .
    }
    OPTIONAL {
        ?kabKota sch:menyediakan ?tps .
        ?tps rdf:type sch:TempatPenampunganSementara .
    }
}
GROUP BY ?kabKota ?label ?provinsi ?timbulan ?persen ?metode
"""

TPS_QUERY = """
SELECT ?tps ?label ?kecamatan ?kontainer ?penyedia
WHERE {
    ?tps rdf:type sch:TempatPenampunganSementara ;
         rdfs:label ?label .
    OPTIONAL { ?tps sch:kecamatan ?kecamatan }
    OPTIONAL { ?tps sch:jumlahKontainer ?kontainer }
    OPTIONAL { ?kabKota sch:menyediakan ?tps . ?kabKota rdfs:label ?penyedia }
}
"""


# Value Formatting
def literal_text(value):
    text = str(value)
    if text == "true":
        return "ya"
    if text == "false":
        return "tidak"
    if text.endswith(".0"):
        return text[:-2]
    return text


def datatype_facts(graph, node):
    facts = []
    for prop, value in graph.predicate_objects(node):
        if isinstance(value, Literal) and prop not in (RDFS.label, RDFS.comment):
            facts.append(f"{label_of(graph, prop)}: {literal_text(value)}")
    return facts


def value_text(graph, value):
    if isinstance(value, BNode):
        members = graph.query(UNION_QUERY, initBindings={"node": value})
        return " atau ".join(label_of(graph, row.member) for row in members)
    if isinstance(value, Literal):
        return literal_text(value)
    text = label_of(graph, value)
    facts = datatype_facts(graph, value)
    if facts:
        text += f" ({', '.join(facts)})"
    return text


def restriction_sentence(graph, row):
    subject = label_of(graph, row["class"])
    prop = label_of(graph, row["property"])
    kind = short(row["kind"])
    value = value_text(graph, row["value"])
    if kind == "maxCardinality" and str(row["value"]) == "0":
        return f"{subject} tidak {prop} apa pun."
    if kind in ("cardinality", "minCardinality", "maxCardinality"):
        return f"{subject} memiliki {kind} {value} untuk {prop}."
    if kind == "allValuesFrom":
        return f"{subject} hanya {prop} {value}."
    return f"{subject} {prop} {value}."


# TBox Documents
def class_documents(graph):
    restrictions = {}
    for row in graph.query(RESTRICTION_QUERY):
        restrictions.setdefault(row["class"], []).append(restriction_sentence(graph, row))

    documents = []
    for cls in graph.subjects(RDF.type, OWL.Class):
        if not isinstance(cls, URIRef):
            continue

        # Label and Comment
        label = label_of(graph, cls)
        text = f"{label} adalah sebuah kelas."
        comment = graph.value(cls, RDFS.comment)
        if comment:
            text += f" {comment}"

        # Class Hierarchy
        parents = [label_of(graph, p) for p in graph.objects(cls, RDFS.subClassOf) if isinstance(p, URIRef)]
        if parents:
            text += f" {label} termasuk {', '.join(parents)}."
        children = [label_of(graph, c) for c in graph.subjects(RDFS.subClassOf, cls) if isinstance(c, URIRef)]
        if children:
            text += f" Subkelas dari {label}: {', '.join(children)}."

        # Class Members
        members = [label_of(graph, m) for m in graph.subjects(RDF.type, cls)]
        if 0 < len(members) <= LIST_LIMIT:
            text += f" Contoh {label}: {', '.join(members)}."
        elif len(members) > LIST_LIMIT:
            text += f" Jumlah individu {label} di knowledge graph: {len(members)}."

        # Restrictions
        for sentence in restrictions.get(cls, []):
            text += f" {sentence}"
        documents.append({"id": "class:" + short(cls), "text": text, "type": "class"})
    return documents


def individual_documents(graph):
    documents = []
    for node in graph.subjects(RDF.type, OWL.NamedIndividual):
        label = label_of(graph, node)
        classes = [label_of(graph, c) for c in graph.objects(node, RDF.type) if c != OWL.NamedIndividual]
        text = f"{label} termasuk {', '.join(classes)}."
        comment = graph.value(node, RDFS.comment)
        if comment:
            text += f" {comment}"
        facts = datatype_facts(graph, node)
        if facts:
            text += f" {label} memiliki {', '.join(facts)}."
        documents.append({"id": "individual:" + short(node), "text": text, "type": "individual"})
    return documents


# ABox Documents
def kabkota_documents(df):
    documents = []
    for _, row in df.iterrows():
        text = f"{row['label']} adalah pemerintah kabupaten/kota di Provinsi {row['provinsi']}."
        if row["timbulan"]:
            text += f" Timbulan sampah {row['label']} adalah {literal_text(row['timbulan'])} ton per hari."
        if row["persen"]:
            text += f" Persentase sampah terkelola {row['label']} adalah {row['persen']} persen."
        if row["metode"]:
            text += f" TPA {row['label']} menggunakan {row['metode']}."
        else:
            text += f" Data metode TPA {row['label']} tidak tersedia."
        if row["jumlahTps"] != "0":
            text += f" {row['label']} menyediakan {row['jumlahTps']} TPS."
        documents.append({"id": "kabkota:" + row["kabKota"], "text": text, "type": "kabkota"})
    return documents


def tps_documents(df):
    documents = []
    for _, row in df.iterrows():
        text = (
            f"TPS {row['label']} adalah tempat penampungan sementara di Kecamatan {row['kecamatan']}, "
            f"disediakan oleh {row['penyedia']}, dengan {row['kontainer']} kontainer."
        )
        documents.append({"id": "tps:" + row["tps"], "text": text, "type": "tps"})
    return documents


# Summary Documents
def summary_documents(kabkota_df, tps_df):
    documents = []
    with_method = kabkota_df[kabkota_df["metode"] != ""]

    # Method Summary
    for metode, group in with_method.groupby("metode"):
        text = f"Jumlah kabupaten/kota yang TPA-nya menggunakan {metode} adalah {len(group)}."
        if len(group) <= LIST_LIMIT:
            names = [f"{r['label']} ({r['provinsi']})" for _, r in group.iterrows()]
            text += f" Daftarnya: {', '.join(names)}."
        ranking = group["provinsi"].value_counts()
        ranking_text = ", ".join(f"{prov} ({count})" for prov, count in ranking.items())
        text += f" Urutan provinsi berdasarkan jumlah kabupaten/kota dengan {metode}: {ranking_text}."
        documents.append({"id": "summary:metode:" + metode, "text": text, "type": "summary"})

    # Province Summary
    for provinsi, group in kabkota_df.groupby("provinsi"):
        counts = group[group["metode"] != ""]["metode"].value_counts()
        count_text = ", ".join(f"{metode} {count}" for metode, count in counts.items())
        total = sum(float(t) for t in group["timbulan"] if t)
        text = (
            f"Provinsi {provinsi} memiliki {len(group)} kabupaten/kota di knowledge graph. "
            f"Jumlah kabupaten/kota per metode TPA: {count_text or 'tidak ada data'}. "
            f"Total timbulan sampah Provinsi {provinsi} adalah {literal_text(round(total, 2))} ton per hari."
        )
        documents.append({"id": "summary:provinsi:" + provinsi, "text": text, "type": "summary"})

    # TPS Summary
    for penyedia, group in tps_df.groupby("penyedia"):
        ranking = group["kecamatan"].value_counts()
        ranking_text = ", ".join(f"{kecamatan} ({count})" for kecamatan, count in ranking.items())
        text = f"{penyedia} menyediakan {len(group)} TPS. Urutan kecamatan berdasarkan jumlah TPS: {ranking_text}."
        documents.append({"id": "summary:tps:" + penyedia, "text": text, "type": "summary"})
    return documents


def build_documents(graph):
    """Verbalize classes, individuals, data rows, and aggregate summaries into text documents."""
    kabkota_df = sparql_to_df(graph, KABKOTA_QUERY)
    tps_df = sparql_to_df(graph, TPS_QUERY)
    return (
        class_documents(graph)
        + individual_documents(graph)
        + kabkota_documents(kabkota_df)
        + tps_documents(tps_df)
        + summary_documents(kabkota_df, tps_df)
    )
