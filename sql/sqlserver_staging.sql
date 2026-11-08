-- 4n6Schema v0.1.0 — SQL Server ingestion/staging table.
-- SQL Server 2016+ for ISJSON. Production: add normalized relational domain tables,
-- constraints, permissions, indexes, backups, and migration procedures.
-- This table preserves full JSON records for lossless interchange; it is not the
-- recommended final query model for a high-volume forensic artifact repository.
IF SCHEMA_ID(N'f6s') IS NULL EXEC(N'CREATE SCHEMA [f6s]');
GO
CREATE TABLE [f6s].Records (
    Id UNIQUEIDENTIFIER NOT NULL PRIMARY KEY,
    CaseId UNIQUEIDENTIFIER NOT NULL,
    RecordType NVARCHAR(64) NOT NULL,
    SchemaVersion NVARCHAR(20) NOT NULL,
    SourceSystem NVARCHAR(128) NULL,
    CreatedAt DATETIMEOFFSET(7) NOT NULL,
    UpdatedAt DATETIMEOFFSET(7) NULL,
    PayloadJson NVARCHAR(MAX) NOT NULL,
    LoadedAt DATETIMEOFFSET(7) NOT NULL CONSTRAINT DF_F6S_LoadedAt DEFAULT SYSUTCDATETIME(),
    CONSTRAINT CK_F6S_Json CHECK (ISJSON(PayloadJson) = 1),
    CONSTRAINT CK_F6S_SchemaVersion CHECK (SchemaVersion LIKE '0.%')
);
GO
CREATE INDEX IX_F6S_Records_CaseType ON [f6s].Records(CaseId, RecordType);
CREATE INDEX IX_F6S_Records_CreatedAt ON [f6s].Records(CreatedAt);
GO
-- Import tip: validate JSON Schema and foreign keys in the application before insert.
-- Protect append-only custody, workflow, and audit records from UPDATE/DELETE via permissions.
-- For reporting, build typed views/relational projections and index the required fields.
