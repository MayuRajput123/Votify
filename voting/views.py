from django.shortcuts import render, redirect, reverse
from account.views import account_login
from .models import Position, Candidate, Voter, Votes
from django.http import JsonResponse
from django.utils.text import slugify
from django.contrib import messages
from django.conf import settings
import requests
import json
import datetime
import candidate_checker
from .blockchain import Block, Blockchain, TransactionModel
from .models import Block as DbBlock
from .models import Transaction as DbTransaction


# This is your existing blockchain instance
blockchain = Blockchain()


def index(request):
    if not request.user.is_authenticated:
        return account_login(request)
    # Redirect authenticated users to their dashboard
    if request.user.user_type == '1':
        return redirect(reverse('adminDashboard'))
    else:
        return redirect(reverse('voterDashboard'))


def generate_ballot(display_controls=False):
    positions = Position.objects.order_by('priority').all()
    output = ""
    
    for position in positions:
        candidates_data = ""
        name = position.name
        position_name = slugify(name)
        candidates = Candidate.objects.filter(position=position)
        
        if not candidates:
            continue

        for candidate in candidates:
            if position.max_vote > 1:
                instruction = f"You may select up to {position.max_vote} candidates"
                input_box = f'<input type="checkbox" value="{candidate.id}" class="flat-red {position_name}" name="{position_name}[]">'
            else:
                instruction = "Select only one candidate"
                input_box = f'<input value="{candidate.id}" type="radio" class="flat-red {position_name}" name="{position_name}">'
            
            image = f"/media/{candidate.photo}"
            candidates_data += f'<li>{input_box}<button type="button" class="btn btn-primary btn-sm btn-flat clist platform" data-fullname="{candidate.fullname}" data-bio="{candidate.bio}"><i class="fa fa-search"></i> Platform</button><img src="{image}" height="100px" width="100px" class="clist"><span class="cname clist">{candidate.fullname}</span></li>'

        output += f"""
            <div class="row">
                <div class="col-xs-12">
                    <div class="box box-solid" id="{position.id}">
                        <div class="box-header with-border">
                            <h3 class="box-title"><b>{name}</b></h3>
                        </div>
                        <div class="box-body">
                            <p>{instruction}
                                <span class="pull-right">
                                    <button type="button" class="btn btn-success btn-sm btn-flat reset" data-desc="{position_name}"><i class="fa fa-refresh"></i> Reset</button>
                                </span>
                            </p>
                            <div id="candidate_list">
                                <ul>{candidates_data}</ul>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        """
    return output


def fetch_ballot(request):
    output = generate_ballot(display_controls=True)
    return JsonResponse(output, safe=False)


def dashboard(request):
    user = request.user
    if user.voter.voted:
        # If user has voted, show the results/receipt
        context = {
            'my_votes': Votes.objects.filter(voter=user.voter),
        }
        return render(request, "voting/voter/result.html", context)
    else:
        # If user has not voted, redirect them to the ballot page
        return redirect(reverse('show_ballot'))


def show_ballot(request):
    if request.user.voter.voted:
        messages.error(request, "You have voted already")
        return redirect(reverse('voterDashboard'))
    
    ballot = generate_ballot(display_controls=False)
    context = {
        'ballot': ballot
    }
    return render(request, "voting/voter/ballot.html", context)


def preview_vote(request):
    if request.method != 'POST':
        return JsonResponse({'error': True, 'text': 'Invalid request method'})

    output = ""
    form = dict(request.POST)
    form.pop('csrfmiddlewaretoken', None)
    error = False
    
    for position in Position.objects.all():
        pos_slug = slugify(position.name)
        
        if position.max_vote > 1:
            key = f"{pos_slug}[]"
            candidate_ids = form.get(key)
            if not candidate_ids:
                continue
            if len(candidate_ids) > position.max_vote:
                return JsonResponse({'error': True, 'text': f"You can only select up to {position.max_vote} candidates for {position.name}"})
            
            voted_candidates = []
            for candidate_id in candidate_ids:
                try:
                    candidate = Candidate.objects.get(id=candidate_id, position=position)
                    voted_candidates.append(f'<li><i class="fa fa-check-square-o"></i> {candidate.fullname}</li>')
                except Candidate.DoesNotExist:
                    return JsonResponse({'error': True, 'text': 'Invalid candidate selection.'})
            
            output += f"<div class='row votelist'><span class='col-sm-4'><span class='pull-right'><b>{position.name} :</b></span></span><span class='col-sm-8'><ul style='list-style-type:none; margin-left:-40px'>{''.join(voted_candidates)}</ul></span></div><hr/>"

        else:
            key = pos_slug
            candidate_id = form.get(key)
            if not candidate_id:
                continue
            try:
                candidate = Candidate.objects.get(id=candidate_id[0], position=position)
                output += f"<div class='row votelist'><span class='col-sm-4'><span class='pull-right'><b>{position.name} :</b></span></span><span class='col-sm-8'><i class='fa fa-check-circle-o'></i> {candidate.fullname}</span></div><hr/>"
            except Candidate.DoesNotExist:
                return JsonResponse({'error': True, 'text': 'Invalid candidate selection.'})

    context = {
        'error': error,
        'list': output
    }
    return JsonResponse(context)


def submit_ballot(request):
    if request.method != 'POST':
        messages.error(request, "Please, browse the system properly")
        return redirect(reverse('show_ballot'))

    voter = request.user.voter
    if voter.voted:
        messages.error(request, "You have voted already")
        return redirect(reverse('voterDashboard'))

    # This is the slow part that we need to make asynchronous later
    if not candidate_checker.check_is_voter_valid(str(request.user)):
        messages.error(request, "Face verification failed. Please try again.")
        return redirect(reverse('show_ballot'))

    form = dict(request.POST)
    form.pop('csrfmiddlewaretoken', None)
    form.pop('submit_vote', None)

    if not form:
        messages.error(request, "Please select at least one candidate")
        return redirect(reverse('show_ballot'))

    # Process votes
    votes_to_save = []
    for position in Position.objects.all():
        pos_slug = slugify(position.name)
        
        if position.max_vote > 1:
            candidate_ids = form.get(f"{pos_slug}[]")
            if candidate_ids and len(candidate_ids) <= position.max_vote:
                for cid in candidate_ids:
                    try:
                        candidate = Candidate.objects.get(id=cid, position=position)
                        votes_to_save.append(Votes(voter=voter, candidate=candidate, position=position))
                    except Candidate.DoesNotExist:
                        messages.error(request, "An error occurred with your vote. Please try again.")
                        return redirect(reverse('show_ballot'))
        else:
            candidate_id = form.get(pos_slug)
            if candidate_id:
                try:
                    candidate = Candidate.objects.get(id=candidate_id[0], position=position)
                    votes_to_save.append(Votes(voter=voter, candidate=candidate, position=position))
                except Candidate.DoesNotExist:
                    messages.error(request, "An error occurred with your vote. Please try again.")
                    return redirect(reverse('show_ballot'))

    # Save all votes
    for vote in votes_to_save:
        vote.save()

    # Mark voter as voted
    voter.voted = True
    voter.save()

    messages.success(request, "Thank you for casting your vote!")
    return redirect(reverse('voterDashboard'))


def get_voting_results(request):
    blockchain_data = []
    blockchain_blocks = DbBlock.objects.all()

    for block in blockchain_blocks:
        transactions = DbTransaction.objects.filter(block=block)
        transactions_data = []

        for transaction in transactions:
            try:
                voter_info = Voter.objects.get(pk=transaction.voter)
                candidate_info = Candidate.objects.get(pk=transaction.candidate)
                position_info = candidate_info.position

                transaction_data = {
                    'voter_id': transaction.voter,
                    'voter_name': voter_info.admin.get_full_name(),
                    # --- FIXED: Use mobile_number from the CustomUser model ---
                    'voter_phone': voter_info.admin.mobile_number,
                    'candidate_id': transaction.candidate,
                    'candidate_name': candidate_info.fullname,
                    'candidate_photo': candidate_info.photo.url,
                    'candidate_bio': candidate_info.bio,
                    'position_id': position_info.id,
                    'position_name': position_info.name
                }
                transactions_data.append(transaction_data)
            except (Voter.DoesNotExist, Candidate.DoesNotExist):
                continue # Skip if related object is not found

        block_data = {
            'index': block.index,
            'previous_hash': block.previous_hash,
            'timestamp': block.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'nonce': block.nonce,
            'hash': block.hash,
            'transactions': transactions_data
        }
        blockchain_data.append(block_data)

    return JsonResponse({'blockchain': blockchain_data})
