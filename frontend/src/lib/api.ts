export type NodeData={id:string;type:string;label:string;inputs:string[];outputs:string[]}
export type EdgeData={source:string;target:string;source_port?:string|null;target_port?:string|null;condition?:string|null}
export type Citation={document_id:string;title:string;page?:number|null;excerpt?:string|null}
export type ResponseData={response_type:'text'|'plc'|'fbd'|'grafcet';answer:string;used_rag:boolean;nodes:NodeData[];edges:EdgeData[];citations:Citation[];warnings:string[];agent:string;cached:boolean}
export type DocumentData={id:string;title:string;status:'accepted'|'rejected'|'review';reason:string;chunks:number}
async function request<T>(endpoint:string,init?:RequestInit):Promise<T>{const response=await fetch(`/api/${endpoint}`,init);if(!response.ok){const e=await response.json().catch(()=>({detail:'Request failed'}));throw new Error(e.detail||`HTTP ${response.status}`)}return response.json() as Promise<T>}
export const getDocuments=()=>request<DocumentData[]>('documents')
export const chat=(query:string,document_id?:string)=>request<ResponseData>('chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({query,document_id:document_id||null})})
export const upload=(file:File)=>{const form=new FormData();form.append('file',file);return request<DocumentData>('upload',{method:'POST',body:form)}