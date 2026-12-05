-- ============================================================================
-- SIGAP - Sistema de Gerenciamento de Achados e Perdidos
-- Script DDL (Data Definition Language) - PostgreSQL
-- ============================================================================

-- Tipos ENUM
CREATE TYPE tipo_aviso AS ENUM ('ACHADO', 'PERDIDO');
CREATE TYPE status_aviso AS ENUM ('ATIVO', 'ENCERRADO');
CREATE TYPE status_solicitacao AS ENUM ('PENDENTE', 'EM_ANALISE', 'APROVADA', 'RECUSADA', 'CANCELADA');
CREATE TYPE tipo_comprovante AS ENUM ('DOCUMENTO', 'FOTO', 'DESCRICAO', 'OUTRO');
CREATE TYPE resultado_comprovante AS ENUM ('PENDENTE', 'APROVADO', 'REPROVADO');
CREATE TYPE status_devolucao AS ENUM ('PENDENTE', 'CONCLUIDA', 'CANCELADA');

-- ============================================================================
-- Tabelas base e de apoio
-- ============================================================================

CREATE TABLE usuario (
    cpf CHAR(11) PRIMARY KEY CHECK (cpf ~ '^[0-9]{11}$'),
    nome VARCHAR(150) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    telefone VARCHAR(20)
);

CREATE TABLE curso (
    id_curso SERIAL PRIMARY KEY,
    nome VARCHAR(150) NOT NULL,
    carga_horaria INT CHECK (carga_horaria > 0)
);

CREATE TABLE cargo (
    id_cargo SERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL
);

CREATE TABLE categoria (
    id_categoria SERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    descricao VARCHAR(255)
);

CREATE TABLE lugar (
    id_lugar SERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    bloco INT,
    andar INT,
    sala INT,
    descricao VARCHAR(255)
);

-- ============================================================================
-- Especializações de Usuário
-- ============================================================================

CREATE TABLE aluno (
    cpf CHAR(11) PRIMARY KEY REFERENCES usuario(cpf) ON DELETE CASCADE,
    id_curso INT NOT NULL REFERENCES curso(id_curso),
    matricula VARCHAR(20) UNIQUE NOT NULL CHECK (matricula ~ '^[0-9]+$')
);

CREATE TABLE funcionario (
    cpf CHAR(11) PRIMARY KEY REFERENCES usuario(cpf) ON DELETE CASCADE,
    id_cargo INT NOT NULL REFERENCES cargo(id_cargo),
    matricula_funcional VARCHAR(20) UNIQUE NOT NULL CHECK (matricula_funcional ~ '^[0-9]+$')
);

CREATE TABLE gerente_achados_e_perdidos (
    cpf CHAR(11) PRIMARY KEY REFERENCES funcionario(cpf) ON DELETE CASCADE
);

-- ============================================================================
-- Núcleo e fluxo operacional
-- ============================================================================

CREATE TABLE objeto (
    id_objeto SERIAL PRIMARY KEY,
    id_categoria INT NOT NULL REFERENCES categoria(id_categoria),
    id_lugar INT NOT NULL REFERENCES lugar(id_lugar),
    nome VARCHAR(100) NOT NULL,
    descricao VARCHAR(255)
);

CREATE TABLE aviso (
    id_aviso SERIAL PRIMARY KEY,
    cpf_usuario CHAR(11) NOT NULL REFERENCES usuario(cpf),
    id_objeto INT UNIQUE NOT NULL REFERENCES objeto(id_objeto),
    data_envio DATE NOT NULL DEFAULT CURRENT_DATE,
    hora_envio TIME NOT NULL DEFAULT CURRENT_TIME,
    descricao VARCHAR(255),
    status status_aviso NOT NULL DEFAULT 'ATIVO',
    tipo tipo_aviso NOT NULL
);

CREATE TABLE solicitacao_retirada (
    id_solicitacao SERIAL PRIMARY KEY,
    cpf_usuario CHAR(11) NOT NULL REFERENCES usuario(cpf),
    id_objeto INT NOT NULL REFERENCES objeto(id_objeto),
    data_solicitacao DATE NOT NULL DEFAULT CURRENT_DATE,
    hora_solicitacao TIME NOT NULL DEFAULT CURRENT_TIME,
    status status_solicitacao NOT NULL DEFAULT 'PENDENTE',
    descricao VARCHAR(255)
);

CREATE TABLE comprovante_propriedade (
    id_comprovante SERIAL PRIMARY KEY,
    id_solicitacao INT NOT NULL REFERENCES solicitacao_retirada(id_solicitacao),
    tipo tipo_comprovante NOT NULL,
    descricao_comprovante_propriedade VARCHAR(255),
    resultado resultado_comprovante NOT NULL DEFAULT 'PENDENTE'
);

CREATE TABLE devolucao (
    id_devolucao SERIAL PRIMARY KEY,
    cpf_usuario CHAR(11) NOT NULL REFERENCES usuario(cpf),
    id_objeto INT UNIQUE NOT NULL REFERENCES objeto(id_objeto),
    cpf_gerente CHAR(11) NOT NULL REFERENCES gerente_achados_e_perdidos(cpf),
    id_solicitacao INT UNIQUE NOT NULL REFERENCES solicitacao_retirada(id_solicitacao),
    descricao_devolucao VARCHAR(255),
    data_devolucao DATE NOT NULL DEFAULT CURRENT_DATE,
    status status_devolucao NOT NULL DEFAULT 'PENDENTE'
);