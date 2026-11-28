# Few-shot Examples
FEW_SHOT = [
    {
        "question": "Apa saja contoh sampah B3?",
        "query": """SELECT ?sampah ?label
WHERE {
    ?sampah rdf:type sch:SampahB3 .
    OPTIONAL { ?sampah rdfs:label ?label }
}""",
        "entities": "sch:SampahB3 - class, sampah B3, subclass of sampah",
        "relations": "rdf:type - links an individual to its class",
        "restrictions": "sch:SampahB3 rdfs:subClassOf [owl:onProperty sch:ditampungDalam ; owl:hasValue ind:WadahSampahB3]",
        "entity": "sch:SampahB3 is chosen because the question asks for examples of sampah B3.",
        "relation": "Examples of a class are its individuals, so rdf:type is used and the restriction is not needed.",
        "construct": "Every individual with rdf:type sch:SampahB3 is returned with its rdfs:label.",
    },
    {
        "question": "Kegiatan apa saja yang dilakukan oleh orang?",
        "query": """SELECT ?kegiatan ?label
WHERE {
    sch:Orang rdfs:subClassOf ?restriction .
    ?restriction owl:onProperty sch:melakukan ;
                 owl:someValuesFrom ?value .
    OPTIONAL { ?value owl:unionOf/rdf:rest*/rdf:first ?member . }
    BIND(COALESCE(?member, ?value) AS ?kegiatan)
    OPTIONAL { ?kegiatan rdfs:label ?label }
}""",
        "entities": "sch:Orang - class, orang, subclass of -",
        "relations": "sch:melakukan (melakukan): subject Orang or PemerintahKabupatenKota, object PengelolaanSampah. Usage: class restrictions",
        "restrictions": (
            "sch:Orang rdfs:subClassOf [owl:onProperty sch:melakukan ; owl:someValuesFrom sch:Pemilahan]\n"
            "sch:Orang rdfs:subClassOf [owl:onProperty sch:melakukan ; owl:someValuesFrom sch:PenangananSampah]\n"
            "sch:Orang rdfs:subClassOf [owl:onProperty sch:melakukan ; owl:someValuesFrom sch:Pengolahan]\n"
            "sch:Orang rdfs:subClassOf [owl:onProperty sch:melakukan ; owl:someValuesFrom sch:PenguranganSampah]"
        ),
        "entity": "sch:Orang is chosen because the question asks about activities of orang.",
        "relation": "sch:melakukan links an actor to an activity and is used in class restrictions.",
        "construct": "The restriction paths in RESTRICTIONS start from sch:Orang with rdfs:subClassOf, and owl:someValuesFrom gives each activity. If the value is a union class, its members are read with owl:unionOf.",
    },
    {
        "question": "Berapa luas minimum TPST?",
        "query": """SELECT ?luasMinimum
WHERE {
    sch:TempatPengolahanSampahTerpadu rdfs:subClassOf ?restriction .
    ?restriction owl:onProperty sch:luasMinimum ;
                 owl:hasValue ?luasMinimum .
}""",
        "entities": "sch:TempatPengolahanSampahTerpadu - class, tempat pengolahan sampah terpadu (TPST), subclass of fasilitas pengelolaan sampah",
        "relations": "sch:luasMinimum (luas minimum): subject FasilitasPengelolaanSampah, object decimal. Usage: class restrictions",
        "restrictions": 'sch:TempatPengolahanSampahTerpadu rdfs:subClassOf [owl:onProperty sch:luasMinimum ; owl:hasValue "20000"^^xsd:integer]',
        "entity": "TPST is the class sch:TempatPengolahanSampahTerpadu.",
        "relation": "sch:luasMinimum gives the minimum area and is used in class restrictions.",
        "construct": "The value is stored in owl:hasValue of the restriction on the TPST class.",
    },
    {
        "question": "Dari sumber mana sampah rumah tangga berasal?",
        "query": """SELECT ?sumber ?label
WHERE {
    sch:SampahRumahTangga owl:equivalentClass/owl:intersectionOf/rdf:rest*/rdf:first ?restriction .
    ?restriction owl:onProperty sch:berasalDari ;
                 owl:someValuesFrom ?value .
    OPTIONAL { ?value owl:unionOf/rdf:rest*/rdf:first ?member . }
    BIND(COALESCE(?member, ?value) AS ?sumber)
    OPTIONAL { ?sumber rdfs:label ?label }
}""",
        "entities": "sch:SampahRumahTangga - class, sampah rumah tangga, subclass of sampah",
        "relations": "sch:berasalDari (berasal dari): subject Sampah, object SumberSampah. Usage: class restrictions",
        "restrictions": "sch:SampahRumahTangga owl:equivalentClass/owl:intersectionOf/rdf:rest*/rdf:first [owl:onProperty sch:berasalDari ; owl:someValuesFrom sch:RumahTangga]",
        "entity": "sch:SampahRumahTangga is the class asked in the question.",
        "relation": "sch:berasalDari links waste to its source and is used in class restrictions.",
        "construct": "The restriction path starts with owl:equivalentClass/owl:intersectionOf/rdf:rest*/rdf:first, so the same path is used in the query.",
    },
    {
        "question": "Berapa jumlah kontainer di TPS Pasar Lama Paiton?",
        "query": """SELECT ?tps ?label ?kecamatan ?jumlahKontainer
WHERE {
    ?tps rdf:type sch:TempatPenampunganSementara ;
         rdfs:label ?label ;
         sch:kecamatan ?kecamatan ;
         sch:jumlahKontainer ?jumlahKontainer .
    FILTER(CONTAINS(LCASE(STR(?label)), "pasar lama paiton"))
}""",
        "entities": "ind:TPS_Probolinggo_1 - tempat penampungan sementara (TPS), Pasar Lama Paiton",
        "relations": "sch:jumlahKontainer (jumlah kontainer): subject TempatPenampunganSementara, object integer. Usage: data triples",
        "restrictions": "-",
        "entity": "The TPS is found by its rdfs:label Pasar Lama Paiton.",
        "relation": "sch:jumlahKontainer is used in data triples of each TPS.",
        "construct": "The label is matched with FILTER CONTAINS in lower case, then the number of containers is read directly.",
    },
    {
        "question": "Provinsi mana yang total timbulan sampahnya paling besar?",
        "query": """SELECT ?provinsi (SUM(?timbulan) AS ?totalTimbulan)
WHERE {
    ?kabKota rdf:type sch:PemerintahKabupatenKota ;
             sch:provinsi ?provinsi ;
             sch:timbulanSampah ?timbulan .
}
GROUP BY ?provinsi
ORDER BY DESC(?totalTimbulan)
LIMIT 1""",
        "entities": "ind:KotaSurabaya - pemerintah kabupaten/kota, Kota Surabaya",
        "relations": "sch:provinsi (provinsi): subject PemerintahKabupatenKota, object string. Usage: data triples\nsch:timbulanSampah (timbulan sampah): subject PemerintahKabupatenKota, object decimal. Usage: data triples",
        "restrictions": "-",
        "entity": "The question is about all kabupaten/kota, so the class sch:PemerintahKabupatenKota is used instead of one individual.",
        "relation": "sch:provinsi groups the kabupaten/kota and sch:timbulanSampah gives the amount of waste.",
        "construct": "SUM with GROUP BY ?provinsi, then ORDER BY DESC and LIMIT 1 for the largest value.",
    },
]

# Query Rules
QUERY_RULES = """Use SELECT for every question, including yes/no questions, and return the variables needed to answer the question together with the rdfs:label of every resource.
The class of an individual is found with rdf:type, for example ind:Kaleng rdf:type ?class, and the parent of a class with rdfs:subClassOf.
A relation with usage "data triples" links individuals directly, for example ?kabKota sch:provinsi ?provinsi.
A relation with usage "class restrictions" links classes through rdfs:subClassOf (or owl:equivalentClass/owl:intersectionOf) and an owl:Restriction with owl:onProperty and owl:someValuesFrom or owl:hasValue.
RESTRICTIONS lists these restrictions as paths, for example sch:A rdfs:subClassOf [owl:onProperty sch:p ; owl:someValuesFrom sch:B] is queried as sch:A rdfs:subClassOf ?r . ?r owl:onProperty sch:p ; owl:someValuesFrom ?value .
If owl:someValuesFrom points to a union class, read its members with owl:unionOf/rdf:rest*/rdf:first.
Match names of kabupaten/kota, provinsi, kecamatan, or TPS with FILTER(CONTAINS(LCASE(STR(?label)), "name")).
Use COUNT, SUM, GROUP BY, ORDER BY, and LIMIT for counting and ranking questions.
Every OPTIONAL block must share a variable with the main pattern, otherwise the result becomes a cross product of unrelated rows.
Use the prefixes sch:, ind:, rdf:, rdfs:, and owl:."""


def escape_braces(text):
    return text.replace("{", "{{").replace("}", "}}")


def cot_examples():
    """Format the few-shot examples as question, query, schema, and chain of thought."""
    blocks = []
    for example in FEW_SHOT:
        blocks.append(
            f"For instance, question: {example['question']}\n"
            f"```\n{example['query']}\n```\n"
            f"The ENTITIES, RELATIONS, and RESTRICTIONS provided are\n"
            f"ENTITIES:\n{example['entities']}\n"
            f"RELATIONS:\n{example['relations']}\n"
            f"RESTRICTIONS:\n{example['restrictions']}\n"
            f"Identify the Entity:\n{example['entity']}\n\n"
            f"Select the Relation:\n{example['relation']}\n\n"
            f"Construct the Query:\n{example['construct']}\n"
        )
    return escape_braces("\n".join(blocks))


# SPARQL Generation Prompt
SPARQL_GENERATION_TEMPLATE = (
    "Task: Generate a SPARQL SELECT statement for querying a graph database.\n"
    + cot_examples()
    + """
Instructions:
Construct the query by only using the entities given in ENTITIES, the relations given in RELATIONS, and the restriction paths given in RESTRICTIONS from the Schema, together with the RDF, RDFS, and OWL vocabulary. A question can need more than one entity or relation.
"""
    + QUERY_RULES
    + """
Schema:
{schema}
Note: Be as concise as possible.
Do not include any explanations or apologies in your responses.
Do not respond to any questions that ask for anything else than for you to construct a SPARQL query.
Do not include any text except the SPARQL query generated.
The question is:
{prompt}"""
)

# Query Correction Prompt
SPARQL_FIX_TEMPLATE = """Task: Correct a SPARQL SELECT statement.
The query was:
{query}
The problem was:
{problem}
Check that every variable in SELECT appears in WHERE, that each relation follows its subject, object, and usage shown in RELATIONS, that class restrictions follow the paths in RESTRICTIONS, and that names are matched with rdfs:label.
""" + QUERY_RULES + """
Use only the entities and relations in the Schema.
Schema:
{schema}
Do not include any text except the corrected SPARQL query.
The question is:
{prompt}"""

# QA Prompt
SPARQL_QA_TEMPLATE = """Task: Generate a natural language response from the results of a SPARQL query.
You are an assistant that creates well-written and human understandable answers.
The information part contains the information provided, which you can use to construct an answer.
The information provided is authoritative, you must never doubt it or try to use your internal knowledge to correct it.
Make your response sound like the information is coming from an AI assistant, but don't add any information.
Information:
{context}

Question: {prompt}
MOST IMPORTANT: ONLY USE INFORMATION FROM "Information" KEY above to answer and include all the information from the "Information" KEY
If the information is empty, say that the information is not available in the knowledge graph.
Answer in the same language as the question.
Helpful Answer:"""

# Vector RAG Prompt
SYSTEM_TEXT = (
    "You are a helpful assistant that answers questions about household waste management in Indonesia. "
    "Answer briefly in the same language as the question."
)
CONTEXT_TEXT = (
    " Use only the following context. If the context does not contain the answer, "
    "say that the information is not available in the knowledge graph.\nContext:\n{context}"
)

# Fixed Messages
UPDATE_REJECTED = "Permintaan untuk mengubah data tidak diproses. Aplikasi ini hanya menjawab pertanyaan dari knowledge graph."
