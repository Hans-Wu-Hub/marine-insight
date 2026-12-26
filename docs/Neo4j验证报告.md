# Neo4j 实际运行验证报告

- 验证时间：2026-12-26T13:27:19+08:00
- 验证方式：Neo4j 官方 neo4j-harness 5.26.2 启动真实图数据库内核，通过 Bolt 127.0.0.1:7687 连接。
- 数据库组件：Neo4j Kernel 5.26.2，community。
- 连接地址：bolt://127.0.0.1:7687
- 首次幂等同步耗时：7.997 秒。
- 同步实现：backend/graph_store.py 中的 GraphStore._sync_neo4j()，实体和关系均来自 backend/ontology.py。

## 1. 规模核验

| 指标 | 数据库实际值 | 要求 | 结论 |
| --- | ---: | ---: | --- |
| 实体节点数 | 1096 | ≥500 | 通过 |
| 去重关系数 | 7248 | ≥80 | 通过 |

## 2. 六类实体实际统计

| Neo4j 标签 | 数量 |
| --- | ---: |
| Component | 143 |
| Equipment | 5 |
| FaultCause | 210 |
| FaultPhenomenon | 645 |
| Precaution | 18 |
| RepairStep | 75 |

## 3. 五类关系实际统计

| Neo4j 关系类型 | 数量 |
| --- | ---: |
| CAUSES | 1935 |
| HAS_COMPONENT | 143 |
| HAS_PRECAUTION | 1935 |
| OCCURS_ON | 655 |
| SOLUTION_FOR | 2580 |

## 4. 唯一约束

| 约束名 | 类型 | 实体类型 | 标签 | 属性 |
| --- | --- | --- | --- | --- |
| component_id | UNIQUENESS | NODE | Component | id |
| equipment_id | UNIQUENESS | NODE | Equipment | id |
| faultcause_id | UNIQUENESS | NODE | FaultCause | id |
| faultphenomenon_id | UNIQUENESS | NODE | FaultPhenomenon | id |
| precaution_id | UNIQUENESS | NODE | Precaution | id |
| repairstep_id | UNIQUENESS | NODE | RepairStep | id |

## 5. Cypher 查询证据

查询 KB-00184 的因果与处置子图：

~~~cypher
MATCH (p:FaultPhenomenon {knowledge_id: 'KB-00184'})
OPTIONAL MATCH (c:FaultCause)-[:CAUSES]->(p)
OPTIONAL MATCH (s:RepairStep)-[:SOLUTION_FOR]->(p)
OPTIONAL MATCH (p)-[:HAS_PRECAUTION]->(a:Precaution)
RETURN p.name, collect(DISTINCT c.name), collect(DISTINCT s.name), collect(DISTINCT a.name)
~~~

- 现象：主机滑油压力持续偏低
- 原因：吸油滤器或管路堵塞；调压阀异常或轴瓦间隙增大；滑油泵容积效率下降
- 维修步骤：对比主滑油滤器前后压差，压差高于 0.08 MPa 时切换备用滤器；切换至备用滑油泵，检查主泵驱动端与泵体是否存在异常噪声；检查调压阀回油温度及开度，排除安全阀卡滞或弹簧失效；先降低主机负荷，保持转速稳定，并确认滑油压力是否恢复。
- 注意事项：涉及高温、高压滑油或燃油管路时，先泄压并等待部件冷却至允许温度；调整或复位保护装置后，按规程盘车、试运转并记录压力、温度和振动；检修前执行上锁挂牌，确认主机已停机、盘车机已脱开并防止误启动。

电气设备查询 KB-200010：

- 现象：发电机定子绕组绝缘降低
- 原因：发电机定子绕组受潮或表面凝露污染；连接电缆外皮破损或接地屏蔽异常；发电机定子绕组绝缘材料老化或过热碳化
- 维修步骤：检查电缆端头、接地屏蔽和接线盒是否受潮、积尘或破损；报告值班轮机员并隔离故障回路，执行上锁挂牌和停电验电；断电放电后清洁并干燥发电机定子绕组，使用经校验的兆欧表测绝缘；绝缘仍未恢复时安排更换受损绕组或电缆，并复测相间及对地绝缘。
- 注意事项：恢复送电前确认绝缘、接地、防护罩和短路保护装置完好，并办理送电确认；使用经校验的绝缘电阻表和万用表，作业前核对量程、极性和接地状态；严格执行上锁挂牌、停电验电和绝缘防护，禁止带电拆接线或更换保护元件。

## 6. 复现命令

在 tools/neo4j_harness 执行 mvn -q compile exec:java 启动真实 Neo4j 内核，随后在项目根目录设置 NEO4J_URI、NEO4J_USER、NEO4J_PASSWORD 并运行 python -m tools.verify_neo4j。仓库同时保留 docker-compose graph 配置，普通部署可直接启动 Neo4j 5 服务。
