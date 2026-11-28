from rdflib import BNode, Literal, URIRef
from rdflib.namespace import RDF, OWL

from app.settings import PREFIX_TEXT, LIST_LIMIT
from app.knowledge.graph import short, prefixed, label_of

CLASS_QUERY = PREFIX_TEXT + """
SELECT ?entity ?label ?comment ?parent
WHERE {
    ?entity rdf:type owl:Class .
    FILTER(isIRI(?entity))
    OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) = "id" || LANG(?label) = "") }
    OPTIONAL { ?entity rdfs:comment ?comment . FILTER(LANG(?comment) = "id" || LANG(?comment) = "") }
    OPTIONAL {
        ?entity rdfs:subClassOf ?parentClass .
        FILTER(isIRI(?parentClass))
        ?parentClass rdfs:label ?parent .
    }
}
"""

INDIVIDUAL_QUERY = PREFIX_TEXT + """
SELECT ?entity ?label ?classLabel
WHERE {
    ?entity rdf:type ?class .
    ?class rdf:type owl:Class .
    FILTER(isIRI(?class))
    OPTIONAL { ?entity rdfs:label ?label }
    OPTIONAL { ?class rdfs:label ?classLabel }
}
"""

PROPERTY_QUERY = PREFIX_TEXT + """
SELECT ?property ?label ?comment ?domain ?range
WHERE {
    { ?property rdf:type owl:ObjectProperty } UNION { ?property rdf:type owl:DatatypeProperty }
    OPTIONAL { ?property rdfs:label ?label }
    OPTIONAL { ?property rdfs:comment ?comment }
    OPTIONAL { ?property rdfs:domain ?domain }
    OPTIONAL { ?property rdfs:range ?range }
}
"""

UNION_QUERY = PREFIX_TEXT + "\nSELECT ?member WHERE { ?node owl:unionOf/rdf:rest*/rdf:first ?member }"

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

VIA_PATH = {
    "subClassOf": "rdfs:subClassOf",
    "equivalentClass": "owl:equivalentClass/owl:intersectionOf/rdf:rest*/rdf:first",
}


# Property Description Helpers
def class_text(graph, node):
    if node is None:
        return "-"
    if isinstance(node, BNode):
        members = graph.query(UNION_QUERY, initBindings={"node": node})
        return " or ".join(short(row.member) for row in members)
    return short(node)


def property_usage(graph, prop):
    in_data = len(list(graph.triples((None, prop, None)))) > 0
    in_restriction = len(list(graph.subjects(OWL.onProperty, prop))) > 0
    if in_data and in_restriction:
        return "data triples and class restrictions"
    if in_restriction:
        return "class restrictions"
    if in_data:
        return "data triples"
    return "not used"


# Candidate Lists
def class_candidates(graph):
    """Describe every named class with its label, parent, and comment."""
    candidates = {}
    for row in graph.query(CLASS_QUERY):
        name = prefixed(row.entity)
        if name in candidates:
            continue
        about = f"{name} - class, {row.label or short(row.entity)}, subclass of {row.parent or '-'}"
        if row.comment:
            about += f". {row.comment}"
        candidates[name] = about
    return [{"name": name, "about": about} for name, about in candidates.items()]


def individual_candidates(graph):
    """Describe every individual with its class and label."""
    candidates = {}
    for row in graph.query(INDIVIDUAL_QUERY):
        name = prefixed(row.entity)
        if name not in candidates:
            candidates[name] = f"{name} - {row.classLabel or '-'}, {row.label or short(row.entity)}"
    return [{"name": name, "about": about} for name, about in candidates.items()]


def relation_candidates(graph):
    """Describe every property with its subject, object, comment, and usage."""
    candidates = {}
    for row in graph.query(PROPERTY_QUERY):
        name = prefixed(row.property)
        if name in candidates:
            continue
        about = (
            f"{name} ({row.label or short(row.property)}): "
            f"subject {class_text(graph, row.domain)}, object {class_text(graph, row.range)}."
        )
        if row.comment:
            about += f" {row.comment}"
        about += f" Usage: {property_usage(graph, URIRef(row.property))}"
        candidates[name] = about
    return [{"name": name, "about": about} for name, about in candidates.items()]


def entity_candidates(graph):
    entities = class_candidates(graph)
    names = {e["name"] for e in entities}
    for individual in individual_candidates(graph):
        if individual["name"] not in names:
            entities.append(individual)
    return entities


# Class Restrictions
def restriction_values(graph, value):
    """Return the restriction value as query text and the names it mentions."""
    if isinstance(value, BNode):
        members = [prefixed(row.member) for row in graph.query(UNION_QUERY, initBindings={"node": value})]
        return f"[owl:unionOf ({' '.join(members)})]", members
    if isinstance(value, Literal):
        return value.n3(graph.namespace_manager), []
    return prefixed(value), [prefixed(value)]


def restriction_candidates(graph):
    """Describe every class restriction as the path from the class to its owl:Restriction node."""
    candidates = []
    for row in graph.query(RESTRICTION_QUERY):
        if not isinstance(row["class"], URIRef):
            continue
        value_text, values = restriction_values(graph, row["value"])
        about = (
            f"{prefixed(row['class'])} {VIA_PATH[str(row['via'])]} "
            f"[owl:onProperty {prefixed(row['property'])} ; {prefixed(row['kind'])} {value_text}]"
        )
        candidates.append({"class": prefixed(row["class"]), "values": values, "about": about})
    return candidates


def linked_restrictions(restrictions, names):
    """Keep the restrictions whose class or value is one of the linked entities."""
    names = set(names)
    return [r for r in restrictions if r["class"] in names or names & set(r["values"])]


# Schema Text
def individual_summary(graph):
    lines = []
    for cls in graph.subjects(RDF.type, OWL.Class):
        members = list(graph.subjects(RDF.type, cls))
        if not members:
            continue

        # Small Classes
        if len(members) <= LIST_LIMIT:
            for member in members:
                lines.append(f"{prefixed(member)} - {label_of(graph, cls)}, {label_of(graph, member)}")

        # Data Classes
        else:
            example = members[0]
            lines.append(
                f"{len(members)} individuals of {prefixed(cls)}, for example {prefixed(example)} "
                f"({label_of(graph, example)}), match them with rdfs:label"
            )
    return lines


def schema_text(entity_lines, relation_lines, restriction_lines):
    return (
        "ENTITIES:\n" + "\n".join(entity_lines)
        + "\nRELATIONS:\n" + "\n".join(relation_lines)
        + "\nRESTRICTIONS:\n" + ("\n".join(restriction_lines) if restriction_lines else "-")
    )


def full_schema(graph):
    """Build the complete schema text: all classes, individual summary, all properties, and all restrictions."""
    entity_lines = [c["about"] for c in class_candidates(graph)] + individual_summary(graph)
    relation_lines = [r["about"] for r in relation_candidates(graph)]
    restriction_lines = [r["about"] for r in restriction_candidates(graph)]
    return schema_text(entity_lines, relation_lines, restriction_lines)
