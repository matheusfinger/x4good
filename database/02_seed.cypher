// ============================================================================
// 0. LIMPEZA INICIAL
// ============================================================================
MATCH (n) DETACH DELETE n;

// ============================================================================
// 1. CRIAÇÃO DE TODOS OS NÓS
// ============================================================================
CREATE
  // Usuários
  (u1:User {id: "usr-01", username: "matheus", name: "Matheus Finger", bio: "Ciência de Dados • UFC", created_at: datetime()}),
  (u2:User {id: "usr-02", username: "felipe",  name: "Felipe Reis",    bio: "Engenharia de Dados e Grafos", created_at: datetime()}),
  (u3:User {id: "usr-03", username: "clara",   name: "Clara Mendes",   bio: "Trilhas, café e fotografia", created_at: datetime()}),
  (u4:User {id: "usr-04", username: "lucas",   name: "Lucas Andrade",  bio: "Desenvolvedor Python e Linux", created_at: datetime()}),
  (u5:User {id: "usr-05", username: "sofia",   name: "Sofia Lima",     bio: "Design, arte e cultura em Fortaleza", created_at: datetime()}),
  (u6:User {id: "usr-06", username: "pedro",   name: "Pedro Rocha",    bio: "Bioinformática e IA", created_at: datetime()}),
  (u7:User {id: "usr-07", username: "marina",  name: "Marina Costa",   bio: "Organizadora de eventos tech", created_at: datetime()}),
  (u8:User {id: "usr-08", username: "perfil_silenciado", name: "Conta Silenciada", bio: "Posts ocultos no feed", created_at: datetime()}),

  // Localizações
  (loc1:Location {
    id: "loc-01",
    nome: "Campus do Pici - UFC",
    cidade: "Fortaleza",
    estado: "CE",
    latitude: -3.7456,
    longitude: -38.5743,
    coordenadas: point({latitude: -3.7456, longitude: -38.5743}),
    chave_unica: "campus do pici - ufc|-3.746|-38.574",
    data_criacao: datetime()
  }),
  (loc2:Location {
    id: "loc-02",
    nome: "Parque Estadual do Cocó",
    cidade: "Fortaleza",
    estado: "CE",
    latitude: -3.7495,
    longitude: -38.4847,
    coordenadas: point({latitude: -3.7495, longitude: -38.4847}),
    chave_unica: "parque estadual do cocó|-3.75|-38.485",
    data_criacao: datetime()
  }),
  (loc3:Location {
    id: "loc-03",
    nome: "Centro Dragão do Mar de Arte e Cultura",
    cidade: "Fortaleza",
    estado: "CE",
    latitude: -3.7214,
    longitude: -38.5206,
    coordenadas: point({latitude: -3.7214, longitude: -38.5206}),
    chave_unica: "centro dragão do mar de arte e cultura|-3.721|-38.521",
    data_criacao: datetime()
  }),

  // Comunidades
  (c1:Community {
    id: "com-01",
    nome: "Ciência de Dados UFC",
    descricao: "Grupo para compartilhar projetos de grafos, IA, eventos e oportunidades na UFC.",
    privada: false,
    data_criacao: datetime()
  }),
  (c2:Community {
    id: "com-02",
    nome: "Trilhas e Natureza CE",
    descricao: "Encontros ao ar livre, trilhas e fotografia pelo Ceará.",
    privada: false,
    data_criacao: datetime()
  }),
  (c3:Community {
    id: "com-03",
    nome: "Python Fortaleza",
    descricao: "Comunidade cearense de desenvolvimento Python, Flask e FastAPI.",
    privada: false,
    data_criacao: datetime()
  }),
  (c4:Community {
    id: "com-04",
    nome: "Cultura & Cinema Independente",
    descricao: "Debates sobre filmes, mostras e eventos culturais.",
    privada: false,
    data_criacao: datetime()
  }),

  // Tópicos e Hashtags
  (t1:Topic {id: "top-01", nome: "Tecnologia", data_criacao: datetime()}),
  (t2:Topic {id: "top-02", nome: "Natureza",   data_criacao: datetime()}),
  (t3:Topic {id: "top-03", nome: "Cultura",    data_criacao: datetime()}),

  (h1:Hashtag {nome: "neo4j",     data_criacao: datetime()}),
  (h2:Hashtag {nome: "python",    data_criacao: datetime()}),
  (h3:Hashtag {nome: "fortaleza", data_criacao: datetime()}),
  (h4:Hashtag {nome: "ufc",       data_criacao: datetime()}),
  (h5:Hashtag {nome: "x4good",    data_criacao: datetime()}),

  // Posts orgânicos
  (p1:Post {
    id: "post-01",
    conteudo: "Acabamos de fechar a modelagem do grafo do X4Good no Neo4j! Muito bom ver tudo conectado.",
    visibilidade: "publico",
    idioma: "pt",
    data_criacao: datetime() - duration({minutes: 10})
  }),
  (p2:Post {
    id: "post-02",
    conteudo: "Alguém anima fazer a trilha do Parque do Cocó neste sábado pela manhã?",
    visibilidade: "publico",
    idioma: "pt",
    data_criacao: datetime() - duration({minutes: 30})
  }),
  (p3:Post {
    id: "post-03",
    conteudo: "Dica rápida de Cypher: usem WITH antes do WHERE depois de um OPTIONAL MATCH para não perder o filtro.",
    visibilidade: "publico",
    idioma: "pt",
    data_criacao: datetime() - duration({hours: 1})
  }),
  (p4:Post {
    id: "post-04",
    conteudo: "Tarde produtiva estudando bancos não relacionais no bloco da computação.",
    visibilidade: "publico",
    idioma: "pt",
    data_criacao: datetime() - duration({hours: 2})
  }),
  (p5:Post {
    id: "post-05",
    conteudo: "Registros do pôr do sol ontem no Dragão do Mar!",
    visibilidade: "publico",
    idioma: "pt",
    data_criacao: datetime() - duration({hours: 3})
  }),
  (p6:Post {
    id: "post-06",
    conteudo: "Quem vai apresentar trabalho nos Encontros Universitários este semestre?",
    visibilidade: "publico",
    idioma: "pt",
    data_criacao: datetime() - duration({hours: 5})
  }),
  (p7:Post {
    id: "post-07",
    conteudo: "Primeiro teste da rede social X4Good no ar!",
    visibilidade: "publico",
    idioma: "pt",
    data_criacao: datetime() - duration({hours: 8})
  }),
  (p_oculto_com:Post {
    id: "post-08",
    conteudo: "Aviso interno do grupo Python Fortaleza sobre o próximo meetup.",
    visibilidade: "publico",
    idioma: "pt",
    data_criacao: datetime() - duration({minutes: 5})
  }),
  (p_silenciado:Post {
    id: "post-09",
    conteudo: "Post de uma conta silenciada que não deve aparecer no dashboard.",
    visibilidade: "publico",
    idioma: "pt",
    data_criacao: datetime() - duration({minutes: 2})
  }),

  // Anúncios
  (ad1:Post:Advertisement {
    id: "ad-01",
    titulo: "Bootcamp Gratuito de Grafos e IA",
    conteudo: "Aprenda modelagem em Neo4j e algoritmos de recomendação na prática com certificado.",
    url_destino: "https://neo4j.com",
    topico_alvo: "Tecnologia",
    visibilidade: "publico",
    idioma: "pt",
    data_criacao: datetime() - duration({minutes: 15}),
    expira_em: datetime() + duration({days: 30})
  }),
  (ad2:Post:Advertisement {
    id: "ad-02",
    titulo: "Equipamentos para Trilhas EcoCE",
    conteudo: "Mochilas, garrafas térmicas e acessórios com 20% de desconto para estudantes.",
    url_destino: "https://example.com/ecoce",
    topico_alvo: "Natureza",
    visibilidade: "publico",
    idioma: "pt",
    data_criacao: datetime() - duration({minutes: 45}),
    expira_em: datetime() + duration({days: 30})
  }),

  // Comentários
  (cm1:Comment {id: "comt-01", conteudo: "Ficou excelente, Felipe! Já testei as consultas aqui.", data_criacao: datetime() - duration({minutes: 5})}),
  (cm2:Comment {id: "comt-02", conteudo: "Eu topo! Vamos combinar o horário no grupo.", data_criacao: datetime() - duration({minutes: 12})}),

  // Eventos
  (e1:Event {
    id: "evt-01",
    nome: "Apresentação Final - Banco de Dados em Grafo",
    descricao: "Demonstração da plataforma X4Good desenvolvida com Flask e Neo4j.",
    data_evento: datetime() + duration({days: 3}),
    link_transmissao: "",
    data_criacao: datetime()
  }),
  (e2:Event {
    id: "evt-02",
    nome: "Meetup Python & Dados Fortaleza",
    descricao: "Palestras curtas sobre ciência de dados, APIs e visualização.",
    data_evento: datetime() + duration({days: 7}),
    link_transmissao: "https://meet.google.com/exemplo-x4good",
    data_criacao: datetime()
  }),
  (e3:Event {
    id: "evt-03",
    nome: "Caminhada Fotográfica no Cocó",
    descricao: "Encontro aberto na entrada principal do parque às 7h.",
    data_evento: datetime() + duration({days: 10}),
    link_transmissao: "",
    data_criacao: datetime()
  }),

  // Dispositivo antigo
  (d_antigo:Device {
    id: "dev-antigo-01",
    nome: "Firefox no Linux",
    sistema: "Linux",
    navegador: "Firefox",
    tipo: "desktop",
    criado_em: datetime() - duration({days: 45})
  })

// ============================================================================
// 2. CRIAÇÃO DE TODOS OS RELACIONAMENTOS (SEGUNDA CLÁUSULA CREATE)
// ============================================================================
CREATE
  // Relacionamentos sociais
  (u1)-[:SEGUE {data_hora: datetime()}]->(u2),
  (u2)-[:SEGUE {data_hora: datetime()}]->(u1),
  (u1)-[:AMIGO_DE {data_hora: datetime()}]->(u2),

  (u1)-[:SEGUE {data_hora: datetime()}]->(u3),
  (u3)-[:SEGUE {data_hora: datetime()}]->(u1),
  (u1)-[:AMIGO_DE {data_hora: datetime()}]->(u3),

  (u1)-[:SEGUE {data_hora: datetime()}]->(u4),
  (u4)-[:SEGUE {data_hora: datetime()}]->(u1),
  (u1)-[:AMIGO_DE {data_hora: datetime()}]->(u4),

  (u1)-[:SEGUE {data_hora: datetime()}]->(u8),
  (u1)-[:SILENCIOU {data_hora: datetime()}]->(u8),

  (u2)-[:SEGUE {data_hora: datetime()}]->(u5),
  (u3)-[:SEGUE {data_hora: datetime()}]->(u5),
  (u4)-[:SEGUE {data_hora: datetime()}]->(u5),

  (u2)-[:SEGUE {data_hora: datetime()}]->(u6),
  (u4)-[:SEGUE {data_hora: datetime()}]->(u6),

  (u3)-[:SEGUE {data_hora: datetime()}]->(u7),

  // Comunidades, sedes e membros
  (c1)-[:TEM_SEDE_EM {data_hora: datetime()}]->(loc1),
  (c2)-[:TEM_SEDE_EM {data_hora: datetime()}]->(loc2),
  (c4)-[:TEM_SEDE_EM {data_hora: datetime()}]->(loc3),

  (u1)-[:MEMBRO_DE {papel: "admin",  data_entrada: datetime()}]->(c1),
  (u2)-[:MEMBRO_DE {papel: "admin",  data_entrada: datetime()}]->(c1),
  (u6)-[:MEMBRO_DE {papel: "membro", data_entrada: datetime()}]->(c1),

  (u3)-[:MEMBRO_DE {papel: "admin",  data_entrada: datetime()}]->(c2),
  (u1)-[:MEMBRO_DE {papel: "membro", data_entrada: datetime()}]->(c2),

  (u2)-[:MEMBRO_DE {papel: "admin",  data_entrada: datetime()}]->(c3),
  (u4)-[:MEMBRO_DE {papel: "membro", data_entrada: datetime()}]->(c3),
  (u3)-[:MEMBRO_DE {papel: "admin",  data_entrada: datetime()}]->(c4),
  (u5)-[:MEMBRO_DE {papel: "membro", data_entrada: datetime()}]->(c4),

  // Posts e vínculos
  (u2)-[:PUBLICOU {data_hora: p1.data_criacao}]->(p1),
  (p1)-[:NA_COMUNIDADE]->(c1),
  (p1)-[:TEM_TOPICO]->(t1),
  (p1)-[:TEM_HASHTAG]->(h1),
  (p1)-[:TEM_HASHTAG]->(h5),
  (p1)-[:EM_LOCAL]->(loc1),
  (u1)-[:MARCADO_EM {marcado_por: "felipe", data_hora: p1.data_criacao}]->(p1),

  (u3)-[:PUBLICOU {data_hora: p2.data_criacao}]->(p2),
  (p2)-[:NA_COMUNIDADE]->(c2),
  (p2)-[:TEM_TOPICO]->(t2),
  (p2)-[:TEM_HASHTAG]->(h3),
  (p2)-[:EM_LOCAL]->(loc2),

  (u4)-[:PUBLICOU {data_hora: p3.data_criacao}]->(p3),
  (p3)-[:TEM_TOPICO]->(t1),
  (p3)-[:TEM_HASHTAG]->(h1),
  (p3)-[:TEM_HASHTAG]->(h2),

  (u1)-[:PUBLICOU {data_hora: p4.data_criacao}]->(p4),
  (p4)-[:TEM_TOPICO]->(t1),
  (p4)-[:TEM_HASHTAG]->(h4),
  (p4)-[:EM_LOCAL]->(loc1),

  (u3)-[:PUBLICOU {data_hora: p5.data_criacao}]->(p5),
  (p5)-[:TEM_TOPICO]->(t3),
  (p5)-[:TEM_HASHTAG]->(h3),
  (p5)-[:EM_LOCAL]->(loc3),

  (u6)-[:PUBLICOU {data_hora: p6.data_criacao}]->(p6),
  (p6)-[:NA_COMUNIDADE]->(c1),
  (p6)-[:TEM_TOPICO]->(t1),
  (p6)-[:TEM_HASHTAG]->(h4),

  (u2)-[:PUBLICOU {data_hora: p7.data_criacao}]->(p7),
  (p7)-[:TEM_HASHTAG]->(h5),

  (u2)-[:PUBLICOU {data_hora: p_oculto_com.data_criacao}]->(p_oculto_com),
  (p_oculto_com)-[:NA_COMUNIDADE]->(c3),

  (u8)-[:PUBLICOU {data_hora: p_silenciado.data_criacao}]->(p_silenciado),

  // Anúncios
  (u7)-[:PUBLICOU {data_hora: ad1.data_criacao}]->(ad1),
  (ad1)-[:TEM_TOPICO]->(t1),
  (u7)-[:PUBLICOU {data_hora: ad2.data_criacao}]->(ad2),
  (ad2)-[:TEM_TOPICO]->(t2),

  // Curtidas e comentários
  (u1)-[:CURTIU {data_hora: datetime()}]->(p1),
  (u3)-[:CURTIU {data_hora: datetime()}]->(p1),
  (u4)-[:CURTIU {data_hora: datetime()}]->(p1),
  (u1)-[:CURTIU {data_hora: datetime()}]->(p2),
  (u2)-[:CURTIU {data_hora: datetime()}]->(p3),

  (u1)-[:COMENTOU {data_hora: cm1.data_criacao}]->(cm1),
  (cm1)-[:EM_POST]->(p1),

  (u1)-[:COMENTOU {data_hora: cm2.data_criacao}]->(cm2),
  (cm2)-[:EM_POST]->(p2),

  // Eventos
  (u1)-[:CRIOU_EVENTO {data_hora: datetime()}]->(e1),
  (e1)-[:NA_COMUNIDADE]->(c1),
  (e1)-[:OCORRE_EM]->(loc1),
  (u1)-[:PARTICIPA_DE {status: "confirmado", data_hora: datetime()}]->(e1),
  (u2)-[:PARTICIPA_DE {status: "confirmado", data_hora: datetime()}]->(e1),

  (u7)-[:CRIOU_EVENTO {data_hora: datetime()}]->(e2),
  (e2)-[:NA_COMUNIDADE]->(c3),
  (e2)-[:OCORRE_EM]->(loc1),
  (u2)-[:PARTICIPA_DE {status: "confirmado", data_hora: datetime()}]->(e2),
  (u4)-[:PARTICIPA_DE {status: "interessado", data_hora: datetime()}]->(e2),

  (u3)-[:CRIOU_EVENTO {data_hora: datetime()}]->(e3),
  (e3)-[:NA_COMUNIDADE]->(c2),
  (e3)-[:OCORRE_EM]->(loc2),
  (u3)-[:PARTICIPA_DE {status: "confirmado", data_hora: datetime()}]->(e3),

  // Dispositivo antigo
  (u1)-[:USA_DISPOSITIVO {
    primeiro_acesso: datetime() - duration({days: 45}),
    ultimo_acesso: datetime() - duration({days: 35}),
    total_acessos: 4
  }]->(d_antigo);