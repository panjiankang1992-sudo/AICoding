<!-- 
SYNC IMPACT REPORT:
- Version change: 1.1.0 → 1.1.1
- Modified principles: None
- Added sections: None  
- Removed sections: None
- Templates requiring updates: ✅ plan-template.md, ✅ spec-template.md, ✅ tasks-template.md (already aligned)
- Follow-up TODOs: None
-->
# AI-PikPak Automation Constitution

## Core Principles

### I. AI-Agent First
AI-agent architectures are the foundation of all system components. Every feature must be designed as an autonomous agent capability with clear trigger conditions and defined action workflows. Components should expose their functionality through well-defined skills that can be orchestrated by AI models.

### II. MCP Integration
All cloud management capabilities must be exposed through Model Context Protocol (MCP) interfaces. Tools for cloud operations (listing files, adding downloads, moving/deleting items) must be accessible via standardized MCP tool definitions to enable AI model integration.

### III. Cloud Automation (NON-NEGOTIABLE)
Automated cloud operations take precedence over manual intervention. All file transfers, downloads, and synchronizations must be handled programmatically with retry mechanisms, error handling, and status reporting. Systems must handle network instability and connection failures gracefully.

### IV. Intelligent Classification
File processing systems must implement smart categorization logic. Files are automatically classified and organized based on type (images/video to date-structured media folders, ebooks with intelligent name cleaning, other files to appropriate directories). Classification logic must preserve meaningful content while removing noise like UUIDs and timestamps.

### V. Declarative Configuration
System behavior is defined through declarative configuration files and skill definitions. Configuration schemas (JSON Schema) must be provided for all configurable components. Settings are managed in structured files rather than hardcoded values, enabling reproducible deployments.

## Security & Privacy

### Secure Cloud Access
- All cloud storage operations must use secure authentication protocols
- Credentials are never hardcoded in source code
- Access tokens have minimal required permissions (principle of least privilege)
- Data transmission occurs over encrypted channels only

### Data Integrity
- File operations must include integrity verification where possible
- Backup and recovery procedures are implemented for critical data
- Sensitive personal information is protected according to privacy regulations
- Audit trails are maintained for all file operations

## Development Workflow

### Skill Development
- New automation capabilities are implemented as OpenClaw skills with defined trigger conditions
- Skills follow a consistent structure with documentation in SKILL.md files
- Skill parameters are validated against JSON Schema definitions
- Skills must provide clear feedback and error reporting

### MCP Tool Implementation
- Cloud operations are wrapped in MCP-compatible tool definitions
- Tools follow consistent parameter naming and response structures
- Error handling includes descriptive messages for AI consumption
- Tools support both synchronous and asynchronous operations as appropriate

## Governance

All development must comply with AI-Agent First and MCP Integration principles. Changes affecting cloud operations require validation against the Cloud Automation principle. New features must demonstrate Intelligent Classification capabilities where applicable and utilize Declarative Configuration patterns. 

System modifications that violate these core principles require explicit justification and approval. All skills and tools must be documented in appropriate SKILL.md and MCP definition files respectively.

**Amendment Procedure**: Amendments to this constitution require documentation in the Sync Impact Report, version bump following semantic versioning rules, and propagation to all dependent templates. The ratification date marks original adoption; last amended date tracks most recent update.

**Version**: 1.1.1 | **Ratified**: 2025-01-15 | **Last Amended**: 2026-04-12