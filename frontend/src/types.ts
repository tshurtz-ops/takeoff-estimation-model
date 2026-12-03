export interface Point { x:number; y:number }
export type Geometry = {type:'point';point:Point}|{type:'line'|'polygon';points:Point[]}|{type:'box';min:Point;max:Point};
export type Review = 'Needs Review'|'Reviewed'|'Approved'|'Rejected';
export interface Item {
  id:string;project_id:string;sheet_id:string;material_name:string;category:string;
  quantity:number;unit:string;unit_price:number;pricing_status?:string;pricing_basis?:string;waste_percent:number;extended_cost:number;adjusted_quantity:number;
  geometry:Geometry|null;source_type:string;confidence:number|null;review_status:Review;notes:string;
  measurement:string|null;parent_id?:string;wall_height?:number;finished_sides?:number;opening_deduction?:number;stud_spacing?:number;
  calculation?:{method:string;formula?:string;assumptions?:Record<string,string>;location:string;inputs:Record<string,string>;source:string;status:string};
  original_quantity?:number;original_ai?:unknown;
}
export interface Sheet {
  id:string;project_id:string;label:string;filename:string;page_number:number;width:number;height:number;
  calibration:{start:Point;end:Point;distance:number;unit:string;feet_per_point:number}|null;
  analysis_status:string;analysis_summary?:string;analysis_warnings?:string[];scale_candidates?:string[];
}
export interface Estimate { subtotal:number;contingency:number;grand_total:number;categories:Record<string,number>;item_count:number;pricing_required:number;unmeasured_estimates:number;needs_review:number }
export interface Project {
  id:string;name:string;description:string;is_example:boolean;contingency_percent:number;
  created_at:string;updated_at:string;sheets:Sheet[];items:Item[];estimate:Estimate;
}
export interface Config { ai_configured:boolean;model:string;message:string;max_upload_mb:number }
export type Mode = 'select'|'pan'|'calibrate'|'length'|'area'|'relocate'|'mark';
export const colors:Record<string,string> = {wall:'#2563eb',door:'#16a36d',window:'#0798bd',flooring:'#8862cf',room:'#8862cf',drywall:'#e68332',framing:'#bc7b3d',annotation:'#d59924',other:'#64748b'};
export const categories = Object.keys(colors);
export const currency = (n:number) => new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(n);
export const number = (n:number) => new Intl.NumberFormat('en-US',{maximumFractionDigits:2}).format(n);
export function points(g:Geometry):Point[] { return g.type==='point'?[g.point]:g.type==='box'?[g.min,g.max]:g.points }
