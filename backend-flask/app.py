# ============================================================
# FLASK FRAMEWORK AND CORE UTILITIES
# ============================================================
from flask import Flask
from flask import request
from flask_cors import CORS
import os

# ============================================================
# SERVICE LAYER IMPORTS
# ============================================================
# All business logic services for handling different types of activities
from services.home_activities import *
from services.notifications import *
from services.user_activities import *
from services.create_activity import *
from services.create_reply import *
from services.activity_replies import *
from services.activity_like import *
from services.activities_trending import *
from services.users_suggested import *
from services.search import *
from services.message_groups import *
from services.messages import *
from services.create_message import *
from services.show_activity import *
from services.users_short import *
from services.users_index import *
from services.update_profile import *

# ============================================================
# AUTHENTICATION - AWS COGNITO
# ============================================================
# JWT token verification for authenticated requests
from lib.cognito_jwt_token import CognitoJwtToken, extract_access_token, TokenVerifyError

# ============================================================
# OBSERVABILITY - OPENTELEMETRY (HONEYCOMB)
# ============================================================
# Distributed tracing setup - currently partially disabled in favor of X-Ray
from opentelemetry import trace
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

# ============================================================
# OBSERVABILITY - AWS X-RAY
# ============================================================
# AWS's distributed tracing service - takes priority over OpenTelemetry Flask instrumentation
from aws_xray_sdk.core import xray_recorder
from aws_xray_sdk.ext.flask.middleware import XRayMiddleware

# ============================================================
# LOGGING - AWS CLOUDWATCH
# ============================================================
# Send application logs to CloudWatch for centralized monitoring
import watchtower
import logging
import sys
import time
from time import strftime

# ============================================================
# ERROR TRACKING - ROLLBAR
# ============================================================
# Third-party error monitoring and tracking service
# import rollbar
# import rollbar.contrib.flask
# from flask import got_request_exception

# ============================================================
# CLOUDWATCH CONFIGURATION
# ============================================================
# Configure log group, region, and stream for CloudWatch Logs
CLOUDWATCH_LOG_GROUP = os.environ.get('CLOUDWATCH_LOG_GROUP', 'cruddur')
AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')
CLOUDWATCH_LOG_STREAM = os.environ.get('CLOUDWATCH_LOG_STREAM', f"app-instance-{int(time.time())}")

# ============================================================
# LOGGER SETUP
# ============================================================
# Configure Python logger to write to both console (STDOUT) and CloudWatch
LOGGER = logging.getLogger(__name__)
# LOG_LEVEL env var (default INFO). Under gunicorn this logger IS Flask's
# app.logger (both are named 'app'), so DEBUG would also emit every
# app.logger.debug() call to CloudWatch. Set LOG_LEVEL=DEBUG locally only.
LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO').upper()
LOGGER.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))

# Console handler - logs appear in docker logs
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.DEBUG)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
console_handler.setFormatter(formatter)
LOGGER.addHandler(console_handler)

# CloudWatch handler - logs sent to AWS CloudWatch (requires AWS credentials)
try:
    cw_handler = watchtower.CloudWatchLogHandler(
        log_group_name=CLOUDWATCH_LOG_GROUP,
        log_stream_name=CLOUDWATCH_LOG_STREAM,
        # region_name=AWS_REGION,  # Not used - watchtower auto-detects region from AWS credentials
        create_log_group=True,
        create_log_stream=True,
    )
    LOGGER.addHandler(cw_handler)
    LOGGER.info("CloudWatch logging configured successfully.")
except Exception as e:
    LOGGER.error(f"Failed to configure CloudWatch logging: {e}")

# ============================================================
# OPENTELEMETRY TRACING SETUP
# ============================================================
# Initialize tracer provider and configure to send traces to OTEL Collector
provider = TracerProvider()
processor = BatchSpanProcessor(OTLPSpanExporter())
provider.add_span_processor(processor)

# ============================================================
# X-RAY CONFIGURATION
# ============================================================
# Configure X-Ray recorder with service name and dynamic naming pattern
xray_url = os.getenv("AWS_XRAY_URL")
xray_recorder.configure(service='backend-flask', dynamic_naming=xray_url)

# ============================================================
# COMMENTED OUT: Console trace exporter
# ============================================================
# Would print OpenTelemetry traces to STDOUT for debugging
# Disabled to reduce log noise - using OTEL Collector instead
#simple_processor = SimpleSpanProcessor(ConsoleSpanExporter())
#provider.add_span_processor(simple_processor)

# Set global tracer provider and get tracer instance for this module
trace.set_tracer_provider(provider)
tracer = trace.get_tracer(__name__)

# ============================================================
# FLASK APP INITIALIZATION
# ============================================================
app = Flask(__name__)

# ============================================================
# COGNITO JWT TOKEN VERIFIER
# ============================================================
# Initialize JWT token verifier with Cognito User Pool configuration
cognito_jwt_token = CognitoJwtToken(
  user_pool_id=os.getenv("AWS_COGNITO_USER_POOL_ID"), 
  user_pool_client_id=os.getenv("AWS_COGNITO_USER_POOL_CLIENT_ID"),
  region=os.getenv("AWS_REGION")
)
 
# ============================================================
# X-RAY MIDDLEWARE
# ============================================================
# Must be initialized FIRST before other Flask instrumentations to avoid conflicts
XRayMiddleware(app, xray_recorder)

# ============================================================
# OPENTELEMETRY INSTRUMENTATION
# ============================================================
# FlaskInstrumentor().instrument_app(app) - DISABLED to prevent conflict with X-Ray middleware
# Only instrumenting outgoing HTTP requests, not the Flask app itself
RequestsInstrumentor().instrument()

# ============================================================
# CORS CONFIGURATION
# ============================================================
# Allow frontend (port 3000) to make requests to backend API (port 4567)
# Pilot #3 finding: per-route decorators overrode this allow-list with flask-cors
# defaults and echoed ANY Origin. They were removed, so this block governs every
# /api/* route. Do not list 'OPTIONS' in a route's methods unless the view returns
# early for OPTIONS: Flask then answers preflights itself. Check with bin/cors-probe.
frontend = os.getenv('FRONTEND_URL')
backend = os.getenv('BACKEND_URL')
origins = [frontend, backend]
cors = CORS(
    app,
  resources={r"/api/*": {
    "origins": origins,  # Only allow requests from these origins
    "allow_headers": ["Authorization", "Content-Type", "if-modified-since"],
    "expose_headers": ["location", "link", "Authorization"],
    "methods": ["OPTIONS", "GET", "HEAD", "POST"]
  }}
    # COMMENTED OUT: Old CORS configuration - kept for reference
    # app,
    # resources={r"/api/*": {"origins": origins}},
    # expose_headers="location,link",
    # allow_headers="content-type,if-modified-since",
    # methods="OPTIONS,GET,HEAD,POST"
)

# ============================================================
# REQUEST LOGGING MIDDLEWARE
# ============================================================
# Runs before every request to log incoming request details for debugging
@app.before_request
def log_request_info():
    print('='*70)
    print('🔍 INCOMING REQUEST')
    print(f'   Method: {request.method}')
    print(f'   Path: {request.path}')
    print(f'   Origin: {request.headers.get("Origin", "NO ORIGIN")}')
    # Audit HIGH-02: never log any part of the bearer token. Presence only.
    print(f'   Authorization header present: {"Authorization" in request.headers}')
    print('='*70)

# =============================================================
# API ENDPOINTS - HEALTH CHECK
# =============================================================
# Simple health check endpoint for load balancer and container health checks
# Returns 200 OK if the Flask app is running
@app.route('/api/health-check')
def health_check():
  return {'success': True, 'version': 1}, 200

# ============================================================
# ROLLBAR INITIALIZATION
# ============================================================
# Initialize Rollbar error tracking only if access token is provided
# rollbar_access_token = os.getenv('ROLLBAR_ACCESS_TOKEN')
# if rollbar_access_token:
#     rollbar.init(
#         rollbar_access_token,
#         'production',  # Environment name for error grouping
#         root=os.path.dirname(os.path.realpath(__file__)),
#         allow_logging_basic_config=False
#     )
#     # Connect Rollbar to Flask's exception handler
#     with app.app_context():
#         got_request_exception.connect(rollbar.contrib.flask.report_exception, app)
# else:
#     print("ROLLBAR_ACCESS_TOKEN not found, Rollbar not initialized.")   

# ============================================================
# ROLLBAR TEST ENDPOINT
# ============================================================
# @app.route('/rollbar/test')
# def rollbar_test():
#     """Send a test message to Rollbar to verify integration"""
#     rollbar.report_message('Hello World!', 'warning')
#     return "Hello World!"

# ============================================================
# RESPONSE LOGGING MIDDLEWARE
# ============================================================
# Runs after every request to log the response for monitoring
@app.after_request
def after_request(response):
    timestamp = strftime('[%Y-%b-%d %H:%M]')
    LOGGER.info('%s %s %s %s %s %s', timestamp, request.remote_addr, request.method, request.scheme, request.full_path, response.status)
    return response

# ============================================================
# API ENDPOINTS - MESSAGE GROUPS
# ============================================================
@app.route("/api/message_groups", methods=['GET'])
def data_message_groups():
    access_token = extract_access_token(request.headers)
    try:
        claims = cognito_jwt_token.verify(access_token)
        # authenicatied request
        app.logger.debug("authenicated")
        cognito_user_id = claims['sub']
        model = MessageGroups.run(cognito_user_id=cognito_user_id)
        if model['errors'] is not None:
         return model['errors'], 422
        else:
         return model['data'], 200
    except TokenVerifyError as e:
        # unauthenicatied request
        app.logger.debug(e)
        return {}, 401

# ============================================================
# API ENDPOINTS - DIRECT MESSAGES
# ============================================================
@app.route("/api/messages/<string:message_group_uuid>", methods=['GET'])
def data_messages(message_group_uuid):
    access_token = extract_access_token(request.headers)
    try:
        claims = cognito_jwt_token.verify(access_token)
        # authenticated request
        app.logger.debug("authenticated")
        cognito_user_id = claims['sub']
        model = Messages.run(
            cognito_user_id=cognito_user_id, 
            message_group_uuid=message_group_uuid
          )
        # Audit HIGH-01: not a participant (or no such group). 404, not 403,
        # so the response does not reveal whether the group exists.
        if model['errors'] == ['message_group_not_found']:
            return model['errors'], 404
        if model['errors'] is not None:
            return model['errors'], 422
        else:
            return model['data'], 200
    except TokenVerifyError as e:
        # unauthenticated request
        app.logger.debug(e)
        return {}, 401 

@app.route("/api/messages", methods=['POST'])
def data_create_message():
  message_group_uuid   = request.json.get('message_group_uuid',None)
  user_receiver_handle = request.json.get('handle',None)
  message = request.json['message']
  access_token = extract_access_token(request.headers)
  try:
    claims = cognito_jwt_token.verify(access_token)
    # authenicatied request
    app.logger.debug("authenicated")
    cognito_user_id = claims['sub']
    if message_group_uuid == None:
      # Create for the first time
      model = CreateMessage.run(
        mode="create",
        message=message,
        cognito_user_id=cognito_user_id,
        user_receiver_handle=user_receiver_handle
      )
    else:
      # Push onto existing Message Group
      model = CreateMessage.run(
        mode="update",
        message=message,
        message_group_uuid=message_group_uuid,
        cognito_user_id=cognito_user_id
      )
    # Audit HIGH-01: posting into a group you are not in.
    if model['errors'] == ['message_group_not_found']:
      return model['errors'], 404
    if model['errors'] is not None:
      return model['errors'], 422
    else:
      return model['data'], 200
  except TokenVerifyError as e:
    # unauthenicatied request
    app.logger.debug(e)
    return {}, 401


# ============================================================
# API ENDPOINTS - HOME FEED
# ============================================================
@app.route("/api/activities/home", methods=['GET'])
@xray_recorder.capture('activities_home')
def data_home():
    """
    Get home activities feed - supports both authenticated and unauthenticated users
    
    Authentication flow:
    1. Extract JWT token from Authorization header
    2. Verify token with AWS Cognito
    3. If valid: return personalized feed
    4. If invalid/missing: return public feed
    """
    # Extract and verify JWT access token
    access_token = extract_access_token(request.headers)
    
    # COMMENTED OUT: Alternative auth header extraction method
    #auth_header = request.headers.get('Authorization')
    #if not auth_header:
        #return {"error": "Authorization header is missing"}, 401

    try:
        # Verify token and get user claims (throws TokenVerifyError if invalid)
        claims = cognito_jwt_token.verify(access_token)

        # Authenticated request - log user info
        app.logger.debug("authenticated")

        # Return personalized feed with user's Cognito ID
        # users.cognito_user_id stores the token's 'sub' (the reply route uses
        # it too), not 'username'. liked_by_me in home.sql depends on this.
        data = HomeActivities().run(cognito_user_id=claims['sub'])

        # COMMENTED OUT: Additional token validation
        #token_type, access_token = auth_header.split()
        #if token_type.lower() != 'bearer':
        return data, 200

    except TokenVerifyError as e:
        # Unauthenticated request - return public feed
        app.logger.debug(e)
        app.logger.debug("unauthenticated")

        data = HomeActivities().run()

        # COMMENTED OUT: Debug logging
        #print(f"Received access token: {access_token}")
        # COMMENTED OUT: Alternative service call with logger
        #data = HomeActivities.run(logger=LOGGER)

        return data, 200

# ============================================================
# API ENDPOINTS - NOTIFICATIONS
# ============================================================
# Signed in only: a caller sees their own notifications and nobody else's
# (Release K). GET/POST only, no 'OPTIONS' (see the CORS note above).
@app.route("/api/notifications", methods=['GET'])
@xray_recorder.capture('notifications_api_call')  # Track this endpoint in X-Ray
def data_notifications():
    """The caller's newest replies and likes, each with an unread flag"""
    cognito_user_id = viewer_id()
    if cognito_user_id is None:
        return {'errors': ['not_authenticated']}, 401
    return Notifications.run(cognito_user_id), 200

@app.route("/api/notifications/unread_count", methods=['GET'])
def data_notifications_unread_count():
    """How many are unread, for the badge in the navigation"""
    cognito_user_id = viewer_id()
    if cognito_user_id is None:
        return {'errors': ['not_authenticated']}, 401
    return {'unread_count': Notifications.unread_count(cognito_user_id)}, 200

@app.route("/api/notifications/read", methods=['POST'])
def data_notifications_read():
    """Mark everything up to the given time as read"""
    cognito_user_id = viewer_id()
    if cognito_user_id is None:
        return {'errors': ['not_authenticated']}, 401
    body = request.get_json(silent=True) or {}
    model = Notifications.mark_read(cognito_user_id, body.get('until'))
    if model['errors'] is not None:
        return {'errors': model['errors']}, 422
    return model['data'], 200

# ============================================================
# API ENDPOINTS - USER PROFILE
# ============================================================
@app.route("/api/activities/@<string:handle>", methods=['GET'])
@xray_recorder.capture('user_api_call')  # Track this endpoint in X-Ray
def data_handle(handle):
    """Get activities for a specific user profile"""
    # Public route. Signed in: liked_by_me reflects the viewer (backlog #26).
    # Logged out or bad token: everyone sees empty hearts. Same pattern as
    # /api/users/suggested.
    access_token = extract_access_token(request.headers)
    cognito_user_id = None
    try:
        claims = cognito_jwt_token.verify(access_token)
        cognito_user_id = claims['sub']
    except TokenVerifyError as e:
        app.logger.debug(f'profile: anonymous ({e})')
    model = UserActivities.run(handle, cognito_user_id=cognito_user_id)
    if model['errors'] is not None:
        return model['errors'], 422
    else:
        return model['data'], 200

# ============================================================
# API ENDPOINTS - SEARCH
# ============================================================
def viewer_id():
    """cognito_user_id of the caller on a public route, or None when signed out."""
    try:
        return cognito_jwt_token.verify(extract_access_token(request.headers))['sub']
    except TokenVerifyError as e:
        app.logger.debug(f'anonymous ({e})')
        return None

@app.route("/api/search", methods=['GET'])
def data_search():
    """Search people and posts by term (Release J). Public, like the feed."""
    model = Search.run(request.args.get('term'), cognito_user_id=viewer_id())
    if model['errors'] is not None:
        return model['errors'], 422
    else:
        return model['data'], 200

# ============================================================
# API ENDPOINTS - CREATE ACTIVITY (CRUD POST)
# ============================================================
@app.route("/api/activities", methods=['POST','OPTIONS'])
def data_activities():
    """Create a new activity/post"""
    # Debug logging for troubleshooting
    print('='*60)
    print('🔍 /api/activities endpoint hit!')
    print(f'   Method: {request.method}')
    # Audit HIGH-02: the full header dump logged the bearer token. Removed.
    print(f'   Origin: {request.headers.get("Origin")}')
    print('='*60)
    
    # Handle CORS preflight request
    if request.method == 'OPTIONS':
        print('✅ Handling OPTIONS preflight request')
        return '', 204
    
    # Verify the caller's identity from the JWT (same pattern as data_update_profile)
    access_token = extract_access_token(request.headers)
    try:
        claims = cognito_jwt_token.verify(access_token)
        cognito_user_id = claims['sub']

        # Extract request data
        message = request.json['message']
        ttl = request.json['ttl']  # Time-to-live for activity expiration
        
        # Backlog #38: never log the post text (stdout goes to CloudWatch).
        print(f'🔍 Request data - message length: {len(message) if isinstance(message, str) else "n/a"}, ttl: {ttl}')
        
        # Create activity in database, attributed to the authenticated user
        model = CreateActivity.run(message, cognito_user_id, ttl)
        
        # Return response based on success/failure
        if model['errors'] is not None:
            print(f'❌ CreateActivity returned errors: {model["errors"]}')
            return model['errors'], 422
        else:
            # Backlog #38: the created row includes the message; log its uuid only.
            created_uuid = model['data'].get('uuid') if isinstance(model['data'], dict) else None
            print(f'✅ CreateActivity succeeded: uuid={created_uuid}')
            return model['data'], 200
    except TokenVerifyError as e:
        # Unauthenticated request - reject rather than attribute the post to anyone
        app.logger.debug(e)
        return {}, 401
    except Exception as e:
        # Catch and log any unexpected errors
        print(f'💥 EXCEPTION in data_activities: {e}')
        import traceback
        traceback.print_exc()
        return {'error': str(e)}, 500

# ============================================================
# API ENDPOINTS - VIEW SINGLE ACTIVITY
# ============================================================
@app.route("/api/activities/<string:activity_uuid>", methods=['GET'])
def data_show_activity(activity_uuid):
    """Get a single activity by UUID"""
    # Public route, so a shared link opens for signed-out visitors too.
    model = ShowActivity.run(activity_uuid, cognito_user_id=viewer_id())
    if model['errors'] is not None:
        return {'errors': model['errors']}, 404
    return model['data'], 200

@app.route("/api/activities/<string:activity_uuid>/replies", methods=['GET'])
def data_activity_replies(activity_uuid):
    """All direct replies to one root activity, oldest first (backs "View N more replies")."""
    # Public route. Signed in: liked_by_me reflects the viewer. Logged out or
    # bad token: everyone sees empty hearts. Same pattern as the profile route.
    access_token = extract_access_token(request.headers)
    cognito_user_id = None
    try:
        claims = cognito_jwt_token.verify(access_token)
        cognito_user_id = claims['sub']
    except TokenVerifyError as e:
        app.logger.debug(f'replies: anonymous ({e})')
    model = ActivityReplies.run(activity_uuid, cognito_user_id=cognito_user_id)
    if model['errors'] is not None:
        return {'errors': model['errors']}, 400
    return model['data'], 200

# ============================================================
# API ENDPOINTS - REPLY TO ACTIVITY
# ============================================================
@app.route("/api/activities/<string:activity_uuid>/reply", methods=['POST'])
def data_activities_reply(activity_uuid):
    """Create a reply to an existing activity"""
    # Verify the caller's identity from the JWT. The handle used to be
    # hardcoded to 'chrisfenton', which meant every reply was attributed
    # to the same person regardless of who posted it.
    access_token = extract_access_token(request.headers)
    try:
        claims = cognito_jwt_token.verify(access_token)
        cognito_user_id = claims['sub']
    except TokenVerifyError as e:
        app.logger.debug(f'reply auth failed: {e}')
        return {'errors': ['not_authenticated']}, 401

    message = request.json.get('message')
    model = CreateReply.run(message, cognito_user_id, activity_uuid)
    if model['errors'] is not None:
        # 400 malformed id, 404 unknown target, 422 anything else
        # (validation or a failed write).
        if 'invalid_activity_uuid' in model['errors']:
            return {'errors': model['errors']}, 400
        if 'activity_not_found' in model['errors']:
            return {'errors': model['errors']}, 404
        return model['errors'], 422
    else:
        return model['data'], 200
    
# ============================================================
# API ENDPOINTS - LIKE / UNLIKE AN ACTIVITY (backlog #18)
# ============================================================
# methods=['POST'] only, no 'OPTIONS': Flask answers the CORS preflight itself
# and the app-wide CORS block adds the headers (see the CORS note above).
@app.route("/api/activities/<string:activity_uuid>/like", methods=['POST'])
def data_activities_like(activity_uuid):
    return like_or_unlike(activity_uuid, like=True)

@app.route("/api/activities/<string:activity_uuid>/unlike", methods=['POST'])
def data_activities_unlike(activity_uuid):
    return like_or_unlike(activity_uuid, like=False)

def like_or_unlike(activity_uuid, like):
    """Shared body for /like and /unlike. Same auth and error mapping as reply."""
    access_token = extract_access_token(request.headers)
    try:
        claims = cognito_jwt_token.verify(access_token)
        cognito_user_id = claims['sub']
    except TokenVerifyError as e:
        app.logger.debug(f'like auth failed: {e}')
        return {'errors': ['not_authenticated']}, 401

    model = ActivityLike.run(cognito_user_id, activity_uuid, like)
    if model['errors'] is not None:
        if 'invalid_activity_uuid' in model['errors']:
            return {'errors': model['errors']}, 400
        if 'activity_not_found' in model['errors']:
            return {'errors': model['errors']}, 404
        return {'errors': model['errors']}, 422
    return model['data'], 200

# ============================================================
# API ENDPOINTS - SIDEBAR: MOST LIKED THIS WEEK, SUGGESTED USERS (#19, #20)
# ============================================================
# GET only, no 'OPTIONS' (see the CORS note above). /api/activities/trending
# is a static path, so Flask matches it before /api/activities/<activity_uuid>.
@app.route("/api/activities/trending", methods=['GET'])
def data_activities_trending():
    return ActivitiesTrending.run(), 200

@app.route("/api/users/suggested", methods=['GET'])
def data_users_suggested():
    # Signed in: exclude the caller. Logged out or bad token: exclude no one.
    access_token = extract_access_token(request.headers)
    cognito_user_id = None
    try:
        claims = cognito_jwt_token.verify(access_token)
        cognito_user_id = claims['sub']
    except TokenVerifyError as e:
        app.logger.debug(f'suggested users: anonymous ({e})')
    return UsersSuggested.run(cognito_user_id), 200

# ============================================================
# API ENDPOINTS - USERS SHORT INFO
# ============================================================    
    
@app.route("/api/users/@<string:handle>/short", methods=['GET'])
def data_users_short(handle):
  data = UsersShort.run(handle)
  return data, 200 

# ============================================================
# API ENDPOINTS - USERS DIRECTORY (PEOPLE)
# ============================================================
@app.route("/api/users", methods=['GET','OPTIONS'])
def data_users_index():
  # OPTIONS preflight handled the same way as data_activities
  if request.method == 'OPTIONS':
    return '', 204
  return UsersIndex.run(), 200 

# ============================================================
# API ENDPOINTS - UPDATE PROFILE
# ============================================================
@app.route("/api/profile/update", methods=['POST'])
def data_update_profile():
    """Update user profile bio and display name"""
    bio = request.json.get('bio', None)
    display_name = request.json.get('display_name', None)
    
    access_token = extract_access_token(request.headers)
    try:
        claims = cognito_jwt_token.verify(access_token)
        cognito_user_id = claims['sub']
        model = UpdateProfile.run(
            cognito_user_id=cognito_user_id,
            bio=bio,
            display_name=display_name
        )
        if model['errors'] is not None:
            return model['errors'], 422
        else:
            return model['data'], 200
    except TokenVerifyError as e:
        app.logger.debug(e)
        return {}, 401   

# ============================================================
# APPLICATION ENTRY POINT
# ============================================================
if __name__ == "__main__":
    # Run Flask development server with debug mode enabled
    # Debug mode provides better error messages and auto-reloading
    app.run(debug=True)