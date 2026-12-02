import {useMemo} from 'react'
import {ReactFlow,Background,Controls,type Node,type Edge,MarkerType} from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import type {NodeData,EdgeData} from '../lib/api'
export function Diagram({nodes,edges}:{nodes:NodeData[];edges:EdgeData[]}){
 const flowNodes=useMemo<Node[]>(()=>nodes.map((n,i)=>({id:n.id,position:{x:(i%3)*240,y:Math.floor(i/3)*150},data:{label:<div className="diagram-label"><strong>{n.label}</strong><small>{n.type}</small>{n.inputs.length>0&&<span>IN: {n.inputs.join(', ')}</span>}{n.outputs.length>0&&<span>OUT: {n.outputs.join(', ')}</span>}</div>},style:{background:'#17304b',color:'#e8f1fd',border:'1px solid #567896',borderRadius:10,width:190}})),[nodes])
 const flowEdges=useMemo<Edge[]>(()=>edges.map((e,i)=>({id:`${e.source}-${e.target}-${i}`,source:e.source,target:e.target,label:e.condition||undefined,animated:true,markerEnd:{type:MarkerType.ArrowClosed},style:{stroke:'#38bdf8'}})),[edges])
 if(!nodes.length)return null
 return <section className="diagram"><div className="section-heading">Engineering diagram <span>{nodes.length} blocks / {edges.length} links</span></div><div className="flow-canvas"><ReactFlow nodes={flowNodes} edges={flowEdges} fitView><Background color="#28445e"/><Controls/></ReactFlow></div></section>
}