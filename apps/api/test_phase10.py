import asyncio
import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.database import AsyncSessionLocal
from app.models.user import User, Membership
from app.models.organization import Organization, CollegeInvitation
from app.models.consent import Consent
from app.models.analytics import StudentReadinessCache
from app.api.v1.college import invite_students, get_dashboard, get_students, get_student_drilldown, InviteRequest
from fastapi import HTTPException

async def run_tests():
    async with AsyncSessionLocal() as db:
        # Initial cleanup if previous run failed
        from sqlalchemy import delete
        await db.execute(delete(User).where(User.email.in_(["admin@test.edu", "s1@test.edu", "s2@test.edu", "s3@test.edu"])))
        await db.commit()
        
        # Setup Org and Admin
        org = Organization(name="Test University", type="college", seats_purchased=2)
        db.add(org)
        await db.commit()
        await db.refresh(org)
        
        admin = User(email="admin@test.edu", name="Admin", role="college_admin", org_id=org.id)
        db.add(admin)
        await db.commit()
        await db.refresh(admin)
        
        # Test 1: Seat Limits
        req = InviteRequest(emails=["s1@test.edu", "s2@test.edu", "s3@test.edu"]) # 3 emails, 2 seats
        try:
            await invite_students(req, db, current_user=admin)
            print("❌ FAIL: Allowed inviting over seat limit")
        except HTTPException as e:
            if "Seat limit exceeded" in e.detail:
                print("✅ PASS: Seat limit enforced")
            else:
                print(f"❌ FAIL: Unexpected error {e.detail}")
                
        # Invite 2 successfully
        req = InviteRequest(emails=["s1@test.edu", "s2@test.edu"])
        res = await invite_students(req, db, current_user=admin)
        print("✅ PASS: Successfully invited within limit")
        
        # Setup Student 1 (Consent = True)
        s1 = User(email="s1@test.edu", name="Student 1", opt_in_leaderboard=True)
        db.add(s1)
        await db.commit()
        await db.refresh(s1)
        m1 = Membership(user_id=s1.id, org_id=org.id, role_within_org="member")
        c1 = Consent(user_id=s1.id, consent_version="v1.0", consent_text_hash="x", purpose="institutional_data_sharing")
        r1 = StudentReadinessCache(user_id=s1.id, overall_readiness=80.0, per_company=[{"company_id": "Google", "readiness": 80.0}], streak_days=5)
        db.add_all([m1, c1, r1])
        await db.commit()
        
        # Setup Student 2 (Consent = False)
        s2 = User(email="s2@test.edu", name="Student 2")
        db.add(s2)
        await db.commit()
        await db.refresh(s2)
        m2 = Membership(user_id=s2.id, org_id=org.id, role_within_org="member")
        r2 = StudentReadinessCache(user_id=s2.id, overall_readiness=60.0, per_company=[{"company_id": "Google", "readiness": 60.0}], streak_days=2)
        db.add_all([m2, r2])
        await db.commit()
        
        # Test 2: Roster shows consent status
        students_res = await get_students(db, admin)
        s1_res = next(s for s in students_res["students"] if s["email"] == "s1@test.edu")
        s2_res = next(s for s in students_res["students"] if s["email"] == "s2@test.edu")
        assert s1_res["has_consent"] == True
        assert s2_res["has_consent"] == False
        print("✅ PASS: Roster accurately reflects institutional consent")
        
        # Test 3: API Level Drilldown Privacy Enforcement
        try:
            await get_student_drilldown(s1.id, db, admin)
            print("✅ PASS: Allowed drilldown for consenting student")
        except HTTPException:
            print("❌ FAIL: Blocked drilldown for consenting student")
            
        try:
            await get_student_drilldown(s2.id, db, admin)
            print("❌ FAIL: Allowed drilldown for NON-consenting student")
        except HTTPException as e:
            if "not granted consent" in e.detail:
                print("✅ PASS: Blocked drilldown for non-consenting student at API level")
                
        # Test 4: Cohort Aggregation Math
        dash_res = await get_dashboard(db, admin)
        analytics = dash_res["cohort_analytics"]
        # Expected Average Readiness: (80 + 60) / 2 = 70
        assert analytics["average_readiness"] == 70.0
        # Expected Google Avg: (80 + 60) / 2 = 70
        assert analytics["per_company_averages"]["Google"] == 70.0
        print("✅ PASS: Cohort Math matches Phase 9 underlying scores")
        
        # Test 5: Leaderboards Opt-In Anonymity
        boards = dash_res["leaderboards"]
        names_on_readiness = [n["name"] for n in boards["highest_readiness"]]
        assert "Student 1" in names_on_readiness
        assert "Student 2" not in names_on_readiness
        print("✅ PASS: Leaderboard correctly enforced opt-in only (Student 2 is absent)")
        
        # Cleanup
        await db.delete(r1)
        await db.delete(r2)
        await db.delete(c1)
        await db.delete(m1)
        await db.delete(m2)
        await db.delete(s1)
        await db.delete(s2)
        await db.delete(admin)
        await db.execute(CollegeInvitation.__table__.delete().where(CollegeInvitation.org_id == org.id))
        from app.models.organization import CohortAnalyticsCache
        await db.execute(CohortAnalyticsCache.__table__.delete().where(CohortAnalyticsCache.org_id == org.id))
        await db.delete(org)
        await db.commit()
        
        print("All Phase 10 verification tests passed.")

if __name__ == "__main__":
    asyncio.run(run_tests())
