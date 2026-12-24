const results = document.querySelector('#results');
const adminPage = location.pathname.startsWith('/admin/');
function element(parent, tag, text) {
    const node = document.createElement(tag);
    node.textContent = text;
    parent.append(node);
    return node;
}
function card(title, detail) {
    const box = element(results, 'article', '');
    element(box, 'h3', title);
    element(box, 'p', detail);
    return box;
}
function action(box, label, url, payload, method = 'PUT') {
    const button = element(box, 'button', label);
    button.className = 'btn btn-primary';
    button.onclick = async () => {
        button.disabled = true;
        try {
            const data = typeof payload === 'function' ? payload() : payload;
            if (Object.values(data).includes(null)) return;
            await apiRequest(url, {method, body: JSON.stringify(data)});
            location.reload();
        } catch (error) { alert(error.message); }
        finally { button.disabled = false; }
    };
}
async function operations() {
    const {bookings, partners} = await apiRequest('/bookings/operations/');
    element(results, 'h2', 'Bookings · ' + bookings.length);
    for (const b of bookings) {
        const box = card(b.number + ' · ' + b.service, [b.date,b.time,b.area,b.status].join(' · '));
        for (const p of b.eligible) {
            action(box, 'Assign ' + p.first_name + ' #' + p.id, '/bookings/' + b.id + '/assign/', {partner_id:p.id}, 'POST');
        }
        if (!b.eligible.length && b.status === 'PENDING') element(box,'p','No available partner for this slot and area.');
    }
    element(results, 'h2', 'Partners · ' + partners.length);
    for (const p of partners) {
        const box = card(p.first_name + ' ' + p.last_name + ' #' + p.id,
            'KYC ' + p.verification_status + ' · Approval ' + p.approval_status);
        const base = '/partners/admin/' + p.id;
        if (p.aadhaar_reference_id && p.verification_status === 'PENDING') {
            element(box,'p',p.aadhaar_reference_id + ' · Last four ' + p.aadhaar_last4);
            action(box,'Verify demo KYC',base+'/verify/',{action:'VERIFY'});
            action(box,'Reject',base+'/verify/',()=>({action:'REJECT',rejection_reason:prompt('Reason')}));
        }
        if (p.verification_status === 'VERIFIED' && p.approval_status !== 'APPROVED')
            action(box,'Approve',base+'/approval/',{action:'APPROVE'});
    }
}
async function partner() {
    const p = await apiRequest('/partners/me/');
    const profile = card(p.first_name, 'KYC ' + p.verification_status + ' · Approval ' + p.approval_status);
    if (p.verification_status !== 'VERIFIED') {
        if (p.aadhaar_reference_id && p.verification_status === 'PENDING')
            return element(profile,'p','Waiting for admin verification.');
        return action(profile,'Submit simulated KYC','/partners/kyc/',{
            aadhaar_last4:'0000', aadhaar_reference_id:'DEMO-'+p.id, verification_method:'DEMO'
        });
    }
    if (p.approval_status !== 'APPROVED') return;
    const jobs = await apiRequest('/bookings/partner/my-jobs/');
    element(results,'h2','Jobs · ' + jobs.length);
    for (const j of jobs) {
        const box = card(j.service_name + ' · ' + j.status, [j.booking_number,j.booking_date,j.start_time,j.location,'₹'+j.price].join(' · '));
        const base = '/bookings/assignments/' + j.assignment_id;
        if (j.status === 'ASSIGNED') {
            action(box,'Accept',base+'/action/',{action:'ACCEPT'});
            action(box,'Decline',base+'/action/',()=>({action:'REJECT',rejection_reason:prompt('Reason')}));
        }
        if (['CONFIRMED','IN_PROGRESS'].includes(j.status)) {
            const step = j.status === 'CONFIRMED' ? 'start' : 'complete';
            action(box,'Enter ' + step + ' code',base+'/'+step+'/',()=>({action:step.toUpperCase(),otp:prompt('Customer OTP')}));
        }
    }
    const [services, selected, areas, slots, ratings] = await Promise.all(
        ['/services/','/partners/services/','/partners/service-areas/','/partners/availability/','/reviews/partner/'].map(url=>apiRequest(url)));
    const box = card('Service coverage', selected.map(s=>s.service_name).join(', ') || 'Choose your services');
    for (const s of services.filter(s=>!selected.some(row=>row.service===s.id)))
        action(box,'+ '+s.name,'/partners/services/',{service:s.id},'POST');
    const area = card('Areas',areas.map(a=>a.city+' '+a.pincode).join(', '));
    action(area,'Add area','/partners/service-areas/',()=>({city:prompt('City'),locality:prompt('Locality'),pincode:prompt('PIN code')}),'POST');
    const days = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];
    const schedule = card('Weekly availability',slots.map(s=>days[s.day_of_week]+' '+s.start_time+'–'+s.end_time).join(', '));
    days.forEach((day,day_of_week)=>action(schedule,'+ '+day,'/partners/availability/',()=>({
        day_of_week,start_time:prompt('Start HH:MM','08:00'),end_time:prompt('End HH:MM','18:00')
    }),'POST'));
    const reviews = card('Reviews · '+ratings.total_reviews,'Average rating '+ratings.average_rating);
    for (const review of ratings.reviews) element(reviews,'p',review.rating+' ★ '+review.comment);
}
if (adminPage ? protectAdminPage() : protectPartnerPage()) {
    document.querySelector('#heading').textContent = adminPage ? 'Operations' : 'Partner workspace';
    (adminPage ? operations() : partner()).catch(error=>element(results,'p',error.message));
}
