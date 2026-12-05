-- ============================================================================
-- SIGAP - Sistema de Gerenciamento de Achados e Perdidos
-- Script DML (Data Manipulation Language) - Carga inicial de dados
-- ============================================================================

-- 1. Cursos
INSERT INTO curso (nome, carga_horaria) VALUES
('Engenharia de Software', 3200),
('Sistemas de Informação', 3000),
('Engenharia da Computação', 3600),
('Redes de Computadores', 2800),
('Design Digital', 2800),
('Análise e Desenvolvimento de Sistemas', 2400),
('Ciência da Computação', 3200);

-- 2. Cargos
INSERT INTO cargo (nome) VALUES
('Técnico em Tecnologia da Informação'),
('Analista de Sistemas'),
('Assistente Administrativo'),
('Bolsista'),
('Estagiário');

-- 3. Categorias
INSERT INTO categoria (nome, descricao) VALUES
('Eletrônicos', 'Celulares, fones de ouvido, carregadores e periféricos'),
('Documentos', 'Carteira de estudante, RG, CNH e cartões'),
('Acessórios', 'Garrafas térmicas, chaves, óculos e relógios'),
('Materiais Escolares', 'Cadernos, livros, estojos e calculadoras'),
('Vestuário', 'Casacos, bonés e mochilas');

-- 4. Lugares
INSERT INTO lugar (nome, bloco, andar, sala, descricao) VALUES
('Laboratório de Informática', 1, 1, 2, 'Laboratório de Informática localizado no bloco 1, andar 1'),
('Biblioteca', 2, 1, 5, 'Biblioteca localizada no bloco 2, andar 1'),
('Bloco Administrativo', 1, 0, 1, 'Setor administrativo e atendimento ao estudante'),
('Auditório', 3, 0, 1, 'Auditório principal do campus'),
('Cantina', 4, 0, NULL, 'Área de convivência e alimentação');

-- 5. Usuários
INSERT INTO usuario (cpf, nome, email, telefone) VALUES
('10000039810', 'Ana Moreira Cavalcante', 'ana.moreira1@alu.ufc.br', '(88) 99243-9156'),
('10012685208', 'Lucas Ferreira Lima', 'lucas.lima@alu.ufc.br', '(88) 99112-3344'),
('10062614860', 'Mariana Costa Nogueira', 'mariana.nogueira@alu.ufc.br', '(88) 99876-5432'),
('10095046305', 'Carlos Eduardo Mendes', 'carlos.mendes@ufc.br', '(88) 98888-7777'),
('10097472743', 'Fernanda Sousa Oliveira', 'fernanda.oliveira@ufc.br', '(88) 98765-4321');

-- 6. Alunos
INSERT INTO aluno (cpf, id_curso, matricula) VALUES
('10000039810', 7, '202100001'),
('10012685208', 1, '202300145'),
('10062614860', 2, '202400289');

-- 7. Funcionários
INSERT INTO funcionario (cpf, id_cargo, matricula_funcional) VALUES
('10095046305', 1, '1800009'),
('10097472743', 3, '1800010');

-- 8. Gerentes de Achados e Perdidos
INSERT INTO gerente_achados_e_perdidos (cpf) VALUES
('10095046305'),
('10097472743');

-- 9. Objetos
INSERT INTO objeto (id_categoria, id_lugar, nome, descricao) VALUES
(1, 1, 'Fone de ouvido', 'Fone de ouvido de cor verde, em ótimo estado'),
(2, 2, 'Carteira de estudante', 'Carteira universitária encontrada próxima às mesas de estudo');

-- 10. Avisos
INSERT INTO aviso (cpf_usuario, id_objeto, data_envio, hora_envio, descricao, status, tipo) VALUES
('10012685208', 1, '2026-03-05', '15:20:00', 'Fone de ouvido verde encontrado no laboratório', 'ENCERRADO', 'ACHADO'),
('10000039810', 2, '2026-03-06', '10:15:00', 'Carteira de estudante encontrada na biblioteca', 'ATIVO', 'ACHADO');

-- 11. Solicitações de Retirada
INSERT INTO solicitacao_retirada (cpf_usuario, id_objeto, data_solicitacao, hora_solicitacao, status, descricao) VALUES
('10062614860', 1, '2026-03-06', '19:40:00', 'APROVADA', 'Solicitação de retirada de fone de ouvido');

-- 12. Comprovantes de Propriedade
INSERT INTO comprovante_propriedade (id_solicitacao, tipo, descricao_comprovante_propriedade, resultado) VALUES
(1, 'DESCRICAO', 'Descrição detalhada de características internas e marca do fone', 'APROVADO');

-- 13. Devoluções
INSERT INTO devolucao (cpf_usuario, id_objeto, cpf_gerente, id_solicitacao, descricao_devolucao, data_devolucao, status) VALUES
('10062614860', 1, '10097472743', 1, 'Devolução de fone de ouvido ao solicitante', '2026-03-07', 'CONCLUIDA');