from io import BytesIO
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from app.api.deps import get_current_user, require_owner
from app.db.session import get_db
from app.models import ApprovalRequest, Quotation, User
from app.services.approvals import ApprovalError, create_order_approval, decide_approval, edit_approval

router=APIRouter(tags=["approvals"])
class QuoteItem(BaseModel):
    product_id:int
    quantity:str
class QuoteRequest(BaseModel):
    items:list[QuoteItem]=Field(min_length=1,max_length=50)
    customer_id:int|None=None
    idempotency_key:str|None=Field(default=None,max_length=120)

@router.post("/approvals/orders",status_code=201)
def request_order_approval(payload:QuoteRequest,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    try:
        approval,quote=create_order_approval(db,user=user,items=[item.model_dump() for item in payload.items],customer_id=payload.customer_id,idempotency_key=payload.idempotency_key)
        db.commit()
        return {"approval_id":approval.id,"status":approval.status,"quote_id":quote.quote_no,"subtotal_paise":quote.subtotal_paise,"gst_paise":quote.gst_paise,"total_paise":quote.total_paise,"items":quote.payload["items"]}
    except ApprovalError as exc:
        db.rollback(); raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.get("/approvals")
def list_approvals(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    rows=db.scalars(select(ApprovalRequest).where(ApprovalRequest.store_id==user.store_id).order_by(ApprovalRequest.created_at.desc(),ApprovalRequest.id.desc())).all()
    return [{"id":row.id,"type":row.type,"status":row.status,"execution_status":row.execution_status,"failure_reason":row.failure_reason,"payload":row.payload,"requested_by":row.requested_by,"decided_by":row.decided_by,"created_at":row.created_at.isoformat()} for row in rows]

@router.patch("/approvals/{approval_id}")
def change_approval(approval_id:int,payload:QuoteRequest,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    row=db.scalar(select(ApprovalRequest).where(ApprovalRequest.id==approval_id,ApprovalRequest.store_id==user.store_id))
    if row is None: raise HTTPException(404,"Approval request not found")
    try:
        quote=edit_approval(db,row,[item.model_dump() for item in payload.items],user); db.commit()
        return {"approval_id":row.id,"status":row.status,"total_paise":quote.total_paise,"items":quote.payload["items"]}
    except ApprovalError as exc:
        db.rollback(); raise HTTPException(422,detail=str(exc)) from exc

@router.post("/approvals/{approval_id}/approve")
def approve(approval_id:int,db:Session=Depends(get_db),user:User=Depends(require_owner)):
    try: return decide_approval(db,approval_id,user,approve=True)
    except ApprovalError as exc:
        db.rollback(); raise HTTPException(409,detail=str(exc)) from exc

@router.post("/approvals/{approval_id}/reject")
def reject(approval_id:int,db:Session=Depends(get_db),user:User=Depends(require_owner)):
    try: return decide_approval(db,approval_id,user,approve=False)
    except ApprovalError as exc:
        db.rollback(); raise HTTPException(409,detail=str(exc)) from exc

@router.get("/quotations/{quote_no}/pdf")
def quotation_pdf(quote_no:str,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    quote=db.scalar(select(Quotation).where(Quotation.quote_no==quote_no,Quotation.store_id==user.store_id))
    if quote is None: raise HTTPException(404,"Quotation not found")
    output=BytesIO(); pdf=canvas.Canvas(output,pagesize=A4); width,height=A4
    pdf.setTitle(f"Quotation {quote.quote_no}"); pdf.setFont("Helvetica-Bold",18); pdf.drawString(48,height-56,"VyaparFlow quotation")
    pdf.setFont("Helvetica",10); pdf.drawString(48,height-78,f"Quote: {quote.quote_no}    Date: {quote.created_at.date().isoformat()}")
    y=height-120; pdf.setFont("Helvetica-Bold",10); pdf.drawString(48,y,"Product"); pdf.drawString(280,y,"Qty"); pdf.drawString(350,y,"Price"); pdf.drawString(440,y,"Total")
    y-=20; pdf.setFont("Helvetica",10)
    for item in quote.payload["items"]:
        if y<70: pdf.showPage(); y=height-60
        pdf.drawString(48,y,str(item["product_name"])[:34]); pdf.drawString(280,y,f"{item['quantity']} {item['unit']}"); pdf.drawString(350,y,f"Rs. {item['unit_price_paise']/100:.2f}"); pdf.drawString(440,y,f"Rs. {item['total_paise']/100:.2f}"); y-=18
    y-=12; pdf.drawRightString(width-48,y,f"Subtotal: Rs. {quote.subtotal_paise/100:.2f}"); y-=18; pdf.drawRightString(width-48,y,f"GST: Rs. {quote.gst_paise/100:.2f}"); y-=20; pdf.setFont("Helvetica-Bold",12); pdf.drawRightString(width-48,y,f"Total: Rs. {quote.total_paise/100:.2f}"); pdf.save(); output.seek(0)
    return StreamingResponse(output,media_type="application/pdf",headers={"Content-Disposition":f'attachment; filename="{quote.quote_no}.pdf"'})
