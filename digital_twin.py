
   <!-- ================= AI DIGITAL TWIN ================= -->

<div class="row mt-4">

    <!-- AI Digital Twin -->
    <div class="col-lg-12">

    <div class="card shadow border-0 rounded-4 h-100">

        <div class="card-header bg-primary text-white rounded-top-4">

            <h4 class="mb-0">
                <i class="fas fa-robot"></i>
                AI Digital Twin
            </h4>

        </div>

        <div class="card-body">

            <div class="row align-items-center">

                <!-- Left Side: Avatar -->
                <div class="col-md-5 text-center">

                  <div id="avatar-container"
     data-model="{{ avatar_state.model }}"
     data-state="{{ avatar_state.state }}"
     style="width:100%; height:350px;">
      <div id="avatar-loading">
            Loading Digital Twin...
        </div>
</div>

                </div>

                <!-- Right Side: AI Recommendation -->
                <div class="col-md-7">

                   <h3 class="fw-bold text-primary">
    🎉 Congratulations!
</h3>

<p class="text-muted mb-3">
    You have successfully completed your semester examinations.
    Your Digital Twin celebrates your achievement!
</p>

                    <div class="mb-3">

                        <label class="fw-semibold">
                            AI Confidence
                        </label>

                        <div class="progress mt-2" style="height:20px;">

                            <div class="progress-bar progress-bar-striped progress-bar-animated bg-success"
                                 style="width:{{ probability }}%;">

                                {{ probability }}%

                            </div>

                        </div>

                    </div>

                    <div class="alert alert-info border-0 rounded-3">

                        <h6 class="fw-bold mb-2">
                            <i class="fas fa-lightbulb text-warning"></i>
                            AI Recommendation
                        </h6>

                        <p class="mb-0">
                            {{ recommendation }}
                        </p>

                    </div>

                </div>

            </div>

        </div>