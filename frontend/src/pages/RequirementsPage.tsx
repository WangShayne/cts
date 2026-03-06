import { useEffect, useState } from 'react';
import { Card, Tree, Table, Select, Space, Tag, Input, Button, Drawer, Form, message, Descriptions, Empty } from 'antd';
import { PlusOutlined, SearchOutlined } from '@ant-design/icons';
import { useProjectStore } from '@/stores/projectStore';
import { requirementAPI } from '@/services/api';
import type { Requirement } from '@/types';
import type { DataNode } from 'antd/es/tree';

const statusMap: Record<string, { color: string; label: string }> = {
  draft: { color: 'default', label: '草稿' },
  approved: { color: 'success', label: '已批准' },
  changed: { color: 'warning', label: '已变更' },
  deleted: { color: 'error', label: '已删除' },
};

function reqToTreeNode(req: Requirement): DataNode {
  return {
    key: req.id,
    title: `${req.req_code} - ${req.title}`,
    children: req.children?.map(reqToTreeNode) || [],
  };
}

export default function RequirementsPage() {
  const { projects, currentProject, setCurrentProject, fetchProjects } = useProjectStore();
  const [treeData, setTreeData] = useState<DataNode[]>([]);
  const [requirements, setRequirements] = useState<Requirement[]>([]);
  const [selectedReq, setSelectedReq] = useState<Requirement | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [viewMode, setViewMode] = useState<'tree' | 'list'>('tree');
  const [search, setSearch] = useState('');

  useEffect(() => { if (!projects.length) fetchProjects(); }, [projects.length, fetchProjects]);

  useEffect(() => {
    if (currentProject) loadRequirements();
  }, [currentProject]);

  const loadRequirements = async () => {
    if (!currentProject) return;
    setLoading(true);
    try {
      if (viewMode === 'tree') {
        const res = await requirementAPI.tree(currentProject.id);
        setTreeData(res.data.items.map(reqToTreeNode));
        setRequirements(res.data.items);
      } else {
        const res = await requirementAPI.list(currentProject.id, { search, limit: 200 });
        setRequirements(res.data.items);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSelect = async (keys: any[]) => {
    if (keys.length) {
      const res = await requirementAPI.get(keys[0] as number);
      setSelectedReq(res.data);
      setDrawerOpen(true);
    }
  };

  const columns = [
    { title: '编号', dataIndex: 'req_code', key: 'req_code', width: 120 },
    { title: '标题', dataIndex: 'title', key: 'title', ellipsis: true },
    { title: '模块', dataIndex: 'module', key: 'module', width: 120 },
    { title: '优先级', dataIndex: 'priority', key: 'priority', width: 80 },
    { title: '状态', dataIndex: 'status', key: 'status', width: 100, render: (s: string) => { const info = statusMap[s] || { color: 'default', label: s }; return <Tag color={info.color}>{info.label}</Tag>; } },
    { title: '操作', key: 'actions', width: 120, render: (_: any, record: Requirement) => (
        <Space>
          <Button type="link" size="small" onClick={async () => { const res = await requirementAPI.get(record.id); setSelectedReq(res.data); setDrawerOpen(true); }}>详情</Button>
          <Button type="link" size="small" danger onClick={async () => { await requirementAPI.delete(record.id); loadRequirements(); }}>删除</Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Card
        title="需求管理"
        extra={
          <Space>
            <Select
              style={{ width: 240 }}
              placeholder="选择项目"
              value={currentProject?.id}
              onChange={(id) => setCurrentProject(projects.find(p => p.id === id) || null)}
              options={projects.map(p => ({ label: p.name, value: p.id }))}
            />
            <Select value={viewMode} onChange={setViewMode} style={{ width: 100 }} options={[{ label: '树形', value: 'tree' }, { label: '列表', value: 'list' }]} />
            {viewMode === 'list' && <Input.Search placeholder="搜索需求..." value={search} onChange={e => setSearch(e.target.value)} onSearch={loadRequirements} style={{ width: 200 }} />}
          </Space>
        }
      >
        {!currentProject ? <Empty description="请先选择项目" /> :
          viewMode === 'tree' ? (
            <Tree
              treeData={treeData}
              showLine
              defaultExpandAll
              onSelect={handleSelect}
              style={{ minHeight: 400 }}
            />
          ) : (
            <Table dataSource={requirements} columns={columns} rowKey="id" loading={loading} pagination={{ pageSize: 50 }} />
          )
        }
      </Card>

      <Drawer title="需求详情" open={drawerOpen} onClose={() => setDrawerOpen(false)} width={600}>
        {selectedReq && (
          <Descriptions column={1} bordered size="small">
            <Descriptions.Item label="需求编号">{selectedReq.req_code}</Descriptions.Item>
            <Descriptions.Item label="标题">{selectedReq.title}</Descriptions.Item>
            <Descriptions.Item label="描述">{selectedReq.description || '-'}</Descriptions.Item>
            <Descriptions.Item label="模块">{selectedReq.module || '-'}</Descriptions.Item>
            <Descriptions.Item label="优先级">{selectedReq.priority || '-'}</Descriptions.Item>
            <Descriptions.Item label="ASIL等级">{selectedReq.asil_level || '-'}</Descriptions.Item>
            <Descriptions.Item label="状态"><Tag color={statusMap[selectedReq.status]?.color}>{statusMap[selectedReq.status]?.label || selectedReq.status}</Tag></Descriptions.Item>
            <Descriptions.Item label="版本">{selectedReq.version}</Descriptions.Item>
          </Descriptions>
        )}
      </Drawer>
    </div>
  );
}
